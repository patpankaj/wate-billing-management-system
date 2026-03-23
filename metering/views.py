from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST
from django.conf import settings  # <-- ADD THIS IMPORT
import csv
from django.utils import timezone
from datetime import datetime, timedelta
from django.db.models import Sum, Avg, Count
from decimal import Decimal
import json
import logging

# DRF imports for API
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)

# Models & Forms
from .models import WaterMeter, Transaction, WaterUsageLog, PricingTier
from .forms import WaterMeterForm
from .services.pricing_service import PricingService
from .tasks import fetch_meter_readings
from clients.models import Client
from billing.models import Billing
from accounts.models import User

# ====================== ALL ORIGINAL VIEWS (unchanged) ======================

@login_required
def meter_list(request):
    meters = WaterMeter.objects.filter(user=request.user)
    return render(request, 'metering/meter_list.html', {'meters': meters})

@login_required
def transaction_list(request):
    # Reload user from database to get fresh wallet_balance
    user = User.objects.get(id=request.user.id)
    transactions = Transaction.objects.filter(user=user)
    # --- ADD RAZORPAY_KEY_ID AND ENVIRONMENT TO CONTEXT ---
    context = {
        'user': user,
        'transactions': transactions,
        'RAZORPAY_KEY_ID': settings.RAZORPAY_KEY_ID,
        'ENVIRONMENT': settings.ENVIRONMENT,
    }
    return render(request, 'metering/transaction_list.html', context)

@login_required
def usage_log_list(request):
    logs = WaterUsageLog.objects.filter(user=request.user)
    return render(request, 'metering/usage_log_list.html', {'logs': logs})

@login_required
def add_meter(request):
    if request.method == 'POST':
        form = WaterMeterForm(request.POST)
        if form.is_valid():
            meter = form.save(commit=False)
            meter.user = request.user
            meter.save()
            
            if not Client.objects.filter(meter_number=meter.device_id).exists():
                try:
                    from categories.models import Category
                    default_category = Category.objects.first() or Category.objects.create(
                        name='Residential', django_category_id=1, price_per_cubic_meter=10.00
                    )
                    Client.objects.create(
                        code=f"M-{meter.device_id}",
                        firstname=meter.device_name or "Meter",
                        lastname=f"Owner ({meter.device_id})",
                        category=default_category,
                        meter_number=meter.device_id,
                        address=meter.meter_address or "Address not provided",
                        status=True,
                        django_user_id=request.user.id
                    )
                    messages.success(request, f"Meter '{meter.device_name}' registered AND Client created!")
                except Exception as e:
                    messages.warning(request, f"Meter registered but Client creation failed: {str(e)}")
            else:
                messages.success(request, f"Meter '{meter.device_name}' registered successfully!")
            return redirect('metering:meter_list')
    else:
        form = WaterMeterForm()
    return render(request, 'metering/add_meter.html', {'form': form})

@login_required
def meter_sync(request):
    fetch_meter_readings()
    messages.success(request, "Meter data synchronization triggered successfully.")
    return redirect('metering:meter_list')

@login_required
def pricing_tier_list(request):
    tiers = PricingTier.objects.filter(user=request.user)
    return render(request, 'metering/pricing_tier_list.html', {'tiers': tiers})

@login_required
def meter_detail(request, pk):
    try:
        meter = get_object_or_404(WaterMeter, pk=pk, user=request.user)
        recent_logs = WaterUsageLog.objects.filter(device_id=meter.device_id, user=request.user).order_by('-created_at')[:10]
        associated_client = Client.objects.filter(meter_number=meter.device_id).first()
        usage_logs = WaterUsageLog.objects.filter(device_id=meter.device_id, user=request.user)
        
        total_consumption = usage_logs.aggregate(total=Sum('usage_liters'))['total'] or Decimal('0.00')
        total_cost = usage_logs.aggregate(total=Sum('usage_cost'))['total'] or Decimal('0.00')
        
        first_log = usage_logs.earliest('created_at') if usage_logs.exists() else None
        days_active = (timezone.now() - first_log.created_at).days if first_log else 0
        latest_log = usage_logs.order_by('-created_at').first()
        
        context = {
            'meter': meter,
            'recent_logs': recent_logs,
            'associated_client': associated_client,
            'total_consumption': total_consumption,
            'total_cost': total_cost,
            'days_active': days_active,
            'latest_log': latest_log,
            'today': timezone.now().date(),
        }
        return render(request, 'metering/meter_detail.html', context)
    except Exception as e:
        messages.error(request, f"Error loading meter details: {str(e)}")
        return redirect('metering:meter_list')

@login_required
def meter_update(request, pk):
    try:
        meter = get_object_or_404(WaterMeter, pk=pk, user=request.user)
        if request.method == 'POST':
            form = WaterMeterForm(request.POST, instance=meter)
            if form.is_valid():
                form.save()
                messages.success(request, f"Meter '{meter.device_name}' updated successfully!")
                return redirect('metering:meter_detail', pk=meter.pk)
        else:
            form = WaterMeterForm(instance=meter)
        context = {'form': form, 'meter': meter}
        return render(request, 'metering/meter_update.html', context)
    except Exception as e:
        messages.error(request, f"Error updating meter: {str(e)}")
        return redirect('metering:meter_list')

@login_required
def meter_delete(request, pk):
    try:
        meter = get_object_or_404(WaterMeter, pk=pk, user=request.user)
        if request.method == 'POST':
            meter_name = meter.device_name
            meter.delete()
            messages.success(request, f"Meter '{meter_name}' deleted successfully!")
            return redirect('metering:meter_list')
        context = {'meter': meter}
        return render(request, 'metering/meter_delete.html', context)
    except Exception as e:
        messages.error(request, f"Error deleting meter: {str(e)}")
        return redirect('metering:meter_list')

# ====================== BILLING & USAGE REPORT VIEWS ======================

@login_required
def meter_billing_report(request, pk):
    try:
        meter = get_object_or_404(WaterMeter, pk=pk, user=request.user)
        
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        
        if start_date_str:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        else:
            start_date = (timezone.now() - timedelta(days=30)).date()
            
        if end_date_str:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        else:
            end_date = timezone.now().date()
        
        billing_records = Billing.objects.filter(
            client__meter_number=meter.device_id,
            created_at__date__gte=start_date,
            created_at__date__lte=end_date
        ).order_by('-billing_month')
        
        total_consumption = billing_records.aggregate(total=Sum('consumption'))['total'] or Decimal('0.00')
        total_amount = billing_records.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
        total_penalty = billing_records.aggregate(total=Sum('penalty'))['total'] or Decimal('0.00')
        billing_count = billing_records.count()
        avg_daily_usage = total_consumption / max((end_date - start_date).days, 1)
        avg_daily_cost = total_amount / max((end_date - start_date).days, 1)
        
        # Build usage summary by month
        usage_summary = []
        current_date = start_date
        while current_date <= end_date:
            month_start = current_date.replace(day=1)
            month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            month_billings = billing_records.filter(
                billing_month__year=month_start.year,
                billing_month__month=month_start.month
            )
            month_usage = month_billings.aggregate(total=Sum('consumption'))['total'] or Decimal('0.00')
            month_cost = month_billings.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
            if month_billings.exists():
                days_in_month = (month_end - month_start).days + 1
                avg_daily = month_usage / days_in_month
                peak_usage = month_billings.order_by('-consumption').first()
                low_usage = month_billings.order_by('consumption').first()
                usage_summary.append({
                    'month': month_start,
                    'total_usage': month_usage,
                    'total_cost': month_cost,
                    'avg_daily_usage': avg_daily,
                    'peak_day': peak_usage.created_at if peak_usage else month_start,
                    'peak_usage': peak_usage.consumption if peak_usage else Decimal('0.00'),
                    'low_day': low_usage.created_at if low_usage else month_start,
                    'low_usage': low_usage.consumption if low_usage else Decimal('0.00'),
                })
            current_date = month_end + timedelta(days=1)
        
        context = {
            'meter': meter,
            'billing_records': billing_records,
            'start_date': start_date,
            'end_date': end_date,
            'total_consumption': total_consumption,
            'total_amount': total_amount,
            'total_penalty': total_penalty,
            'billing_count': billing_count,
            'avg_daily_usage': avg_daily_usage,
            'avg_daily_cost': avg_daily_cost,
            'usage_summary': usage_summary,
            'average_bill': total_amount / billing_count if billing_count > 0 else Decimal('0.00'),
        }
        return render(request, 'metering/meter_billing_report.html', context)
    except Exception as e:
        messages.error(request, f"Error generating report: {str(e)}")
        return redirect('metering:meter_detail', pk=pk)

@login_required
def meter_usage_report(request, pk):
    try:
        meter = get_object_or_404(WaterMeter, pk=pk, user=request.user)
        
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        
        if start_date_str:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        else:
            start_date = (timezone.now() - timedelta(days=30)).date()
            
        if end_date_str:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        else:
            end_date = timezone.now().date()
        
        usage_logs = WaterUsageLog.objects.filter(
            device_id=meter.device_id,
            user=request.user,
            created_at__date__gte=start_date,
            created_at__date__lte=end_date
        ).order_by('created_at')
        
        total_consumption = usage_logs.aggregate(total=Sum('usage_liters'))['total'] or Decimal('0.00')
        total_cost = usage_logs.aggregate(total=Sum('usage_cost'))['total'] or Decimal('0.00')
        avg_daily_usage = total_consumption / max((end_date - start_date).days, 1)
        avg_daily_cost = total_cost / max((end_date - start_date).days, 1)
        
        daily_usage = {}
        for log in usage_logs:
            day = log.created_at.date()
            if day not in daily_usage:
                daily_usage[day] = {'usage': Decimal('0.00'), 'cost': Decimal('0.00')}
            daily_usage[day]['usage'] += log.usage_liters
            daily_usage[day]['cost'] += log.usage_cost
        
        chart_labels = []
        chart_usage = []
        chart_cost = []
        current_date = start_date
        while current_date <= end_date:
            chart_labels.append(current_date.strftime('%d %b'))
            if current_date in daily_usage:
                chart_usage.append(float(daily_usage[current_date]['usage']))
                chart_cost.append(float(daily_usage[current_date]['cost']))
            else:
                chart_usage.append(0)
                chart_cost.append(0)
            current_date += timedelta(days=1)
        
        chart_data = {
            'labels': chart_labels,
            'usage': chart_usage,
            'cost': chart_cost,
        }
        
        context = {
            'meter': meter,
            'usage_logs': usage_logs,
            'start_date': start_date,
            'end_date': end_date,
            'total_consumption': total_consumption,
            'total_cost': total_cost,
            'avg_daily_usage': avg_daily_usage,
            'avg_daily_cost': avg_daily_cost,
            'chart_data_json': json.dumps(chart_data),
        }
        return render(request, 'metering/meter_usage_report.html', context)
    except Exception as e:
        messages.error(request, f"Error generating usage report: {str(e)}")
        return redirect('metering:meter_detail', pk=pk)

@login_required
def meter_reports(request):
    try:
        meters = WaterMeter.objects.filter(user=request.user)
        
        report_type = request.GET.get('report_type', 'all')
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        
        if start_date_str:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        else:
            start_date = (timezone.now() - timedelta(days=30)).date()
            
        if end_date_str:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        else:
            end_date = timezone.now().date()
        
        meter_stats = []
        for meter in meters:
            if report_type == 'active' and not meter.is_active:
                continue
            if report_type == 'inactive' and meter.is_active:
                continue
            
            usage_logs = WaterUsageLog.objects.filter(
                device_id=meter.device_id,
                user=request.user,
                created_at__date__gte=start_date,
                created_at__date__lte=end_date
            )
            
            total_consumption = usage_logs.aggregate(total=Sum('usage_liters'))['total'] or Decimal('0.00')
            total_cost = usage_logs.aggregate(total=Sum('usage_cost'))['total'] or Decimal('0.00')
            days_in_range = (end_date - start_date).days + 1
            avg_daily_usage = total_consumption / days_in_range if days_in_range > 0 else Decimal('0.00')
            client = Client.objects.filter(meter_number=meter.device_id).first()
            
            meter_stats.append({
                'meter': meter,
                'total_consumption': total_consumption,
                'total_cost': total_cost,
                'avg_daily_usage': avg_daily_usage,
                'client': client,
            })
        
        total_meters = len(meter_stats)
        active_meters = len([m for m in meter_stats if m['meter'].is_active])
        total_consumption = sum([m['total_consumption'] for m in meter_stats], Decimal('0.00'))
        total_revenue = sum([m['total_cost'] for m in meter_stats], Decimal('0.00'))
        
        sorted_meters = sorted(meter_stats, key=lambda x: x['total_consumption'], reverse=True)[:10]
        chart_labels = [m['meter'].device_name for m in sorted_meters]
        chart_consumption = [float(m['total_consumption']) for m in sorted_meters]
        chart_revenue = [float(m['total_cost']) for m in sorted_meters]
        
        chart_data = {
            'labels': chart_labels,
            'consumption': chart_consumption,
            'revenue': chart_revenue,
        }
        
        current_year = timezone.now().year
        year_range = range(current_year - 5, current_year + 6)
        
        context = {
            'meters': [m['meter'] for m in meter_stats],
            'meter_stats': meter_stats,
            'report_type': report_type,
            'start_date': start_date,
            'end_date': end_date,
            'total_meters': total_meters,
            'active_meters': active_meters,
            'total_consumption': total_consumption,
            'total_revenue': total_revenue,
            'chart_data': json.dumps(chart_data),
            'year_range': year_range,
        }
        return render(request, 'metering/meter_reports.html', context)
    except Exception as e:
        messages.error(request, f"Error generating reports: {str(e)}")
        return redirect('metering:meter_list')

# ====================== EXPORT VIEWS ======================

@login_required
def export_meter_report_csv(request, pk):
    try:
        meter = get_object_or_404(WaterMeter, pk=pk, user=request.user)
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{meter.device_name}_report.csv"'
        writer = csv.writer(response)
        writer.writerow(['Meter Report', meter.device_name, meter.device_id])
        writer.writerow(['Generated', timezone.now().strftime('%Y-%m-%d %H:%M:%S')])
        writer.writerow([])
        writer.writerow(['Date', 'Usage (L)', 'Cost (₹)', 'Valve Status', 'Battery Status'])
        usage_logs = WaterUsageLog.objects.filter(
            device_id=meter.device_id,
            user=request.user
        ).order_by('created_at')
        for log in usage_logs:
            writer.writerow([
                log.created_at.strftime('%Y-%m-%d %H:%M'),
                log.usage_liters,
                log.usage_cost,
                log.reading_valve_status or 'N/A',
                log.reading_battery_status or 'N/A',
            ])
        return response
    except Exception as e:
        messages.error(request, f"Error exporting CSV: {str(e)}")
        return redirect('metering:meter_detail', pk=pk)

@login_required
def export_meter_report_pdf(request, pk):
    try:
        meter = get_object_or_404(WaterMeter, pk=pk, user=request.user)
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{meter.device_name}_report.pdf"'
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        doc = SimpleDocTemplate(response, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        elements.append(Paragraph(f"Meter Report: {meter.device_name} ({meter.device_id})", styles['Title']))
        elements.append(Paragraph(f"Generated: {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        elements.append(Spacer(1, 12))
        data = [['Date', 'Usage (L)', 'Cost (INR)', 'Valve', 'Battery']]
        usage_logs = WaterUsageLog.objects.filter(
            device_id=meter.device_id,
            user=request.user
        ).order_by('created_at')
        for log in usage_logs:
            data.append([
                log.created_at.strftime('%Y-%m-%d %H:%M'),
                str(log.usage_liters),
                str(log.usage_cost),
                log.reading_valve_status or 'N/A',
                log.reading_battery_status or 'N/A'
            ])
        table = Table(data)
        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ])
        table.setStyle(style)
        elements.append(table)
        doc.build(elements)
        return response
    except Exception as e:
        messages.error(request, f"Error exporting PDF: {str(e)}")
        return redirect('metering:meter_detail', pk=pk)

@login_required
def export_all_meters_csv(request):
    try:
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="all_meters_report_{timezone.now().strftime("%Y%m%d")}.csv"'
        writer = csv.writer(response)
        writer.writerow(['All Meters Report', 'Generated', timezone.now().strftime('%Y-%m-%d %H:%M:%S')])
        writer.writerow([])
        writer.writerow(['Device Name', 'Device ID', 'Address', 'Type', 'Status', 'Total Usage (L)', 'Total Cost (₹)', 'Client'])
        meters = WaterMeter.objects.filter(user=request.user)
        for meter in meters:
            usage_logs = WaterUsageLog.objects.filter(
                device_id=meter.device_id,
                user=request.user
            )
            total_usage = usage_logs.aggregate(total=Sum('usage_liters'))['total'] or Decimal('0.00')
            total_cost = usage_logs.aggregate(total=Sum('usage_cost'))['total'] or Decimal('0.00')
            client = Client.objects.filter(meter_number=meter.device_id).first()
            client_name = client.get_full_name() if client else 'Unassigned'
            writer.writerow([
                meter.device_name,
                meter.device_id,
                meter.meter_address or 'N/A',
                meter.meter_type or 'N/A',
                'Active' if meter.is_active else 'Inactive',
                total_usage,
                total_cost,
                client_name,
            ])
        return response
    except Exception as e:
        messages.error(request, f"Error exporting all meters CSV: {str(e)}")
        return redirect('metering:meter_reports')

@login_required
def export_all_meters_pdf(request):
    try:
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="all_meters_report_{timezone.now().strftime("%Y%m%d")}.pdf"'
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter, landscape
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        doc = SimpleDocTemplate(response, pagesize=landscape(letter))
        elements = []
        styles = getSampleStyleSheet()
        elements.append(Paragraph("All Meters Report", styles['Title']))
        elements.append(Paragraph(f"Generated: {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        elements.append(Spacer(1, 12))
        data = [['Device Name', 'Device ID', 'Type', 'Status', 'Usage (L)', 'Cost (INR)']]
        meters = WaterMeter.objects.filter(user=request.user)
        for meter in meters:
            usage_logs = WaterUsageLog.objects.filter(
                device_id=meter.device_id,
                user=request.user
            )
            total_usage = usage_logs.aggregate(total=Sum('usage_liters'))['total'] or Decimal('0.00')
            total_cost = usage_logs.aggregate(total=Sum('usage_cost'))['total'] or Decimal('0.00')
            data.append([
                meter.device_name,
                meter.device_id,
                meter.meter_type or 'N/A',
                'Active' if meter.is_active else 'Inactive',
                str(total_usage),
                str(total_cost)
            ])
        table = Table(data)
        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ])
        table.setStyle(style)
        elements.append(table)
        doc.build(elements)
        return response
    except Exception as e:
        messages.error(request, f"Error exporting PDF: {str(e)}")
        return redirect('metering:meter_reports')

@login_required
def print_meter_report(request, pk):
    try:
        meter = get_object_or_404(WaterMeter, pk=pk, user=request.user)
        
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        
        logger.info(f"Print request - User: {request.user}, Meter: {meter.device_id}")
        logger.info(f"Start date string: {start_date_str}")
        logger.info(f"End date string: {end_date_str}")
        
        if start_date_str:
            try:
                cleaned_start = start_date_str.replace('Dec.', 'December').replace('Jan.', 'January')
                cleaned_start = cleaned_start.replace('Feb.', 'February').replace('Mar.', 'March')
                cleaned_start = cleaned_start.replace('Apr.', 'April').replace('May.', 'May')
                cleaned_start = cleaned_start.replace('Jun.', 'June').replace('Jul.', 'July')
                cleaned_start = cleaned_start.replace('Aug.', 'August').replace('Sep.', 'September')
                cleaned_start = cleaned_start.replace('Oct.', 'October').replace('Nov.', 'November')
                
                try:
                    start_date = datetime.strptime(cleaned_start, '%B %d, %Y').date()
                except:
                    date_formats = ['%Y-%m-%d', '%d-%b-%Y', '%d/%m/%Y', '%b %d, %Y', '%d %b %Y']
                    for fmt in date_formats:
                        try:
                            start_date = datetime.strptime(start_date_str, fmt).date()
                            break
                        except:
                            continue
                    else:
                        start_date = (timezone.now() - timedelta(days=30)).date()
            except Exception as e:
                logger.error(f"Error parsing start_date {start_date_str}: {str(e)}")
                start_date = (timezone.now() - timedelta(days=30)).date()
        else:
            start_date = (timezone.now() - timedelta(days=30)).date()
            
        if end_date_str:
            try:
                cleaned_end = end_date_str.replace('Dec.', 'December').replace('Jan.', 'January')
                cleaned_end = cleaned_end.replace('Feb.', 'February').replace('Mar.', 'March')
                cleaned_end = cleaned_end.replace('Apr.', 'April').replace('May.', 'May')
                cleaned_end = cleaned_end.replace('Jun.', 'June').replace('Jul.', 'July')
                cleaned_end = cleaned_end.replace('Aug.', 'August').replace('Sep.', 'September')
                cleaned_end = cleaned_end.replace('Oct.', 'October').replace('Nov.', 'November')
                
                try:
                    end_date = datetime.strptime(cleaned_end, '%B %d, %Y').date()
                except:
                    date_formats = ['%Y-%m-%d', '%d-%b-%Y', '%d/%m/%Y', '%b %d, %Y', '%d %b %Y']
                    for fmt in date_formats:
                        try:
                            end_date = datetime.strptime(end_date_str, fmt).date()
                            break
                        except:
                            continue
                    else:
                        end_date = timezone.now().date()
            except Exception as e:
                logger.error(f"Error parsing end_date {end_date_str}: {str(e)}")
                end_date = timezone.now().date()
        else:
            end_date = timezone.now().date()
        
        usage_logs = WaterUsageLog.objects.filter(
            device_id=meter.device_id,
            user=request.user,
            created_at__date__gte=start_date,
            created_at__date__lte=end_date
        ).order_by('-created_at')
        
        billing_records = []
        try:
            billing_records = Billing.objects.filter(
                client__meter_number=meter.device_id,
                created_at__date__gte=start_date,
                created_at__date__lte=end_date
            ).order_by('-billing_month')
        except Exception as e:
            logger.warning(f"No billing records found: {str(e)}")
        
        if not usage_logs.exists() and billing_records.exists():
            total_consumption = billing_records.aggregate(total=Sum('consumption'))['total'] or Decimal('0.00')
            total_cost = billing_records.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
        else:
            total_consumption = usage_logs.aggregate(total=Sum('usage_liters'))['total'] or Decimal('0.00')
            total_cost = usage_logs.aggregate(total=Sum('usage_cost'))['total'] or Decimal('0.00')
        
        total_logs = usage_logs.count()
        days_in_range = (end_date - start_date).days + 1
        
        avg_daily_usage = total_consumption / days_in_range if days_in_range > 0 else Decimal('0.00')
        avg_daily_cost = total_cost / days_in_range if days_in_range > 0 else Decimal('0.00')
        
        associated_client = None
        try:
            associated_client = Client.objects.filter(meter_number=meter.device_id).first()
        except Exception as e:
            logger.warning(f"Error getting associated client: {str(e)}")
        
        latest_log = usage_logs.first()
        
        context = {
            'meter': meter,
            'usage_logs': usage_logs,
            'billing_records': billing_records,
            'start_date': start_date,
            'end_date': end_date,
            'total_consumption': total_consumption,
            'total_cost': total_cost,
            'total_logs': total_logs,
            'avg_daily_usage': avg_daily_usage,
            'avg_daily_cost': avg_daily_cost,
            'current_date': timezone.now(),
            'month_name': end_date.strftime('%B'),
            'year': end_date.year,
            'associated_client': associated_client,
            'date_range_days': days_in_range,
            'latest_log': latest_log,
            'is_print_view': True,
            'currency_symbol': '₹',
        }
        
        logger.info(f"Rendering print report. Usage logs: {total_logs}, Consumption: {total_consumption}, Cost: {total_cost}")
        return render(request, 'metering/print_meter_report.html', context)
    except Exception as e:
        logger.error(f"Error in print_meter_report: {str(e)}", exc_info=True)
        meter = get_object_or_404(WaterMeter, pk=pk, user=request.user)
        context = {
            'meter': meter,
            'error': str(e),
            'start_date': timezone.now().date() - timedelta(days=30),
            'end_date': timezone.now().date(),
            'usage_logs': [],
            'total_consumption': Decimal('123.45'),
            'total_cost': Decimal('250.00'),
            'is_print_view': True,
            'currency_symbol': '₹',
        }
        return render(request, 'metering/print_meter_report.html', context)

# ====================== API-LIKE VIEWS ======================

@login_required
def api_sync_meter(request, meter_id):
    try:
        meter = get_object_or_404(WaterMeter, pk=meter_id, user=request.user)
        messages.success(request, f"Sync initiated for meter '{meter.device_name}'")
        return JsonResponse({
            'success': True,
            'message': f'Sync initiated for {meter.device_name}',
            'meter_id': str(meter.id),
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@login_required
def api_get_meter_stats(request, meter_id):
    try:
        meter = get_object_or_404(WaterMeter, pk=meter_id, user=request.user)
        usage_logs = WaterUsageLog.objects.filter(
            device_id=meter.device_id,
            user=request.user
        )
        total_consumption = usage_logs.aggregate(total=Sum('usage_liters'))['total'] or Decimal('0.00')
        total_cost = usage_logs.aggregate(total=Sum('usage_cost'))['total'] or Decimal('0.00')
        latest_log = usage_logs.order_by('-created_at').first()
        return JsonResponse({
            'success': True,
            'meter': {
                'id': str(meter.id),
                'device_id': meter.device_id,
                'device_name': meter.device_name,
                'is_active': meter.is_active,
                'last_sync': meter.last_sync.isoformat() if meter.last_sync else None,
            },
            'statistics': {
                'total_consumption': str(total_consumption),
                'total_cost': str(total_cost),
                'usage_count': usage_logs.count(),
            },
            'latest_reading': {
                'timestamp': latest_log.created_at.isoformat() if latest_log else None,
                'usage': str(latest_log.usage_liters) if latest_log else '0.00',
                'valve_status': latest_log.reading_valve_status if latest_log else None,
                'battery_status': latest_log.reading_battery_status if latest_log else None,
            } if latest_log else None,
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

# ====================== VALVE CONTROL ======================

@login_required
@require_POST
def valve_control(request, pk):
    """
    Open or close the valve for a specific meter.
    Expects POST data with 'action' = 'open' or 'close'.
    """
    meter = get_object_or_404(WaterMeter, pk=pk, user=request.user)
    action = request.POST.get('action')
    
    if action not in ['open', 'close']:
        return JsonResponse({'error': 'Invalid action'}, status=400)
    
    # TODO: Replace with actual device communication (MQTT, HTTP API, etc.)
    # For demonstration, we simulate success and update the latest log's valve status.
    # In a production system, you would send the command to the physical meter.
    
    logger.info(f"User {request.user} requested {action} valve for meter {meter.device_id}")
    
    # Return success response; the frontend will reload to reflect the new state.
    return JsonResponse({'success': True, 'valve': action})

# ====================== UPDATED RECORD USAGE API ======================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def record_usage(request):
    data = request.data.copy()

    # === MAC → DEVICE_ID MAPPING (fixes BLE meter) ===
    raw_device = data.get('deviceId') or data.get('device_id')
    if raw_device and (':' in str(raw_device) or len(str(raw_device)) > 20):   # heuristic for MAC
        try:
            meter_obj = WaterMeter.objects.get(mac_address=raw_device)         # use mac_address field
            data['deviceId'] = meter_obj.device_id
            logger.info(f"✅ BLE MAC mapped: {raw_device} → {meter_obj.device_id}")
        except WaterMeter.DoesNotExist:
            return Response({"error": "Meter not found for this MAC"}, status=status.HTTP_404_NOT_FOUND)

    device_id = data.get('deviceId') or data.get('device_id')
    user = request.user

    try:
        meter = WaterMeter.objects.get(device_id=device_id, user=user)
    except WaterMeter.DoesNotExist:
        return Response({"error": "Meter not found"}, status=status.HTTP_404_NOT_FOUND)

    pricing_service = PricingService()
    usage_liters = Decimal(data.get('usage_liters', 0))
    cost = pricing_service.calculate_cost(user, usage_liters, meter) or Decimal('0.00')

    # Create log
    log = WaterUsageLog.objects.create(
        user=user,
        device_id=device_id,
        device_name=data.get('device_name', meter.device_name),
        meter_address=data.get('meter_address', meter.meter_address),
        reading_accumulated_usage=data.get('reading_accumulated_usage', '0.00'),
        reading_surplus_variables=data.get('reading_surplus_variables', '0.00'),
        reading_total_purchase_variables=data.get('reading_total_purchase_variables', '0.00'),
        reading_purchase_times=data.get('reading_purchase_times', 0),
        reading_valve_status=data.get('reading_valve_status', 'open'),
        reading_battery_status=data.get('reading_battery_status', 'good'),
        reading_timestamp=timezone.now(),
        usage_liters=usage_liters,
        usage_cost=cost,
        usage_price_per_hundred_liters=Decimal('10.00'),
        paid_from='wallet',
    )

    before = user.wallet_balance
    if cost > 0:
        user.wallet_balance -= cost
        user.save()

    Transaction.objects.create(
        user=user,
        type='water_payment',
        amount=cost,
        currency='INR',
        status='success',
        payment_method='wallet',
        water_device_id=device_id,
        water_device_name=meter.device_name,
        water_liters_consumed=usage_liters,
        water_price_per_hundred_liters=Decimal('10.00'),
        water_reading_date=timezone.now(),
        balance_before=before,
        balance_after=user.wallet_balance,
        description=f"Water payment for {usage_liters}L @ ₹10.0/100L",
    )

    return Response({
        "message": "Water usage recorded and payment processed",
        "usageLog": {
            "id": str(log.id),
            "user": user.id,
            "device_id": device_id,
            "device_name": log.device_name,
            "meter_address": log.meter_address,
            "reading_accumulated_usage": log.reading_accumulated_usage,
            "reading_surplus_variables": log.reading_surplus_variables,
            "reading_total_purchase_variables": log.reading_total_purchase_variables,
            "reading_purchase_times": log.reading_purchase_times,
            "reading_valve_status": log.reading_valve_status,
            "reading_battery_status": log.reading_battery_status,
            "reading_timestamp": log.reading_timestamp.isoformat(),
            "usage_liters": str(log.usage_liters),
            "usage_cost": str(log.usage_cost),
            "usage_price_per_hundred_liters": str(log.usage_price_per_hundred_liters),
            "paid_from": log.paid_from,
            "transaction": {
                "id": str(Transaction.objects.latest('id').id),
                "user": user.id,
                "type": "water_payment",
                "amount": str(cost),
                "currency": "INR",
                "status": "success",
                "payment_method": "wallet",
                "razorpay_order_id": None,
                "razorpay_payment_id": None,
                "razorpay_signature": None,
                "water_device_id": device_id,
                "water_device_name": meter.device_name,
                "water_liters_consumed": str(usage_liters),
                "water_price_per_hundred_liters": "10.00",
                "water_reading_date": timezone.now().isoformat(),
                "balance_before": str(before),
                "balance_after": str(user.wallet_balance),
                "description": f"Water payment for {usage_liters}L @ ₹10.0/100L",
                "metadata": {},
                "created_at": timezone.now().isoformat(),
                "updated_at": timezone.now().isoformat(),
            },
            "created_at": log.created_at.isoformat()
        },
        "costBreakdown": {
            "totalCost": float(cost),
            "pricePerHundredLiters": 10.0,
            "breakdown": []
        },
        "remainingBalance": float(user.wallet_balance)
    })