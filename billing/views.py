from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.template.loader import render_to_string
from datetime import datetime
import csv
import json
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
import requests
from django.conf import settings
from .models import Billing
from .forms import BillingForm
from clients.models import Client
from accounts.views import StaffOrAdminRequiredMixin, AdminRequiredMixin

class BillingListView(LoginRequiredMixin, StaffOrAdminRequiredMixin, ListView):
    model = Billing
    template_name = 'billing/billing_list.html'
    context_object_name = 'billings'
    paginate_by = 10

    def get_queryset(self):
        queryset = Billing.objects.select_related('client', 'client__category', 'created_by').order_by('-billing_month')
        search = self.request.GET.get('search')
        status = self.request.GET.get('status')

        if search:
            queryset = queryset.filter(
                Q(client__code__icontains=search) |
                Q(client__firstname__icontains=search) |
                Q(client__lastname__icontains=search)
            )

        if status:
            queryset = queryset.filter(status=status)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['status_choices'] = Billing.BILLING_STATUS
        return context

class BillingCreateView(LoginRequiredMixin, StaffOrAdminRequiredMixin, CreateView):
    model = Billing
    form_class = BillingForm
    template_name = 'billing/billing_form.html'
    success_url = reverse_lazy('billing:billing_list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.rate_per_cubic_meter = form.instance.client.category.price_per_cubic_meter
        messages.success(self.request, 'Billing created successfully.')
        return super().form_valid(form)

class BillingUpdateView(LoginRequiredMixin, UpdateView):
    model = Billing
    form_class = BillingForm
    template_name = 'billing/billing_form.html'
    success_url = reverse_lazy('billing:billing_list')

    def form_valid(self, form):
        messages.success(self.request, 'Billing updated successfully.')
        return super().form_valid(form)

class BillingDeleteView(LoginRequiredMixin, DeleteView):
    model = Billing
    template_name = 'billing/billing_confirm_delete.html'
    success_url = reverse_lazy('billing:billing_list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Billing deleted successfully.')
        return super().delete(request, *args, **kwargs)

@login_required
def billing_detail(request, pk):
    billing = get_object_or_404(Billing, pk=pk)
    context = {
        'billing': billing,
    }
    return render(request, 'billing/billing_detail.html', context)

@login_required
def monthly_report(request):
    month = request.GET.get('month')
    year = request.GET.get('year')

    if not month or not year:
        current_date = datetime.now()
        month = current_date.month
        year = current_date.year
    else:
        month = int(month)
        year = int(year)

    billings = Billing.objects.filter(
        billing_month__month=month,
        billing_month__year=year
    ).select_related('client', 'client__category').order_by('client__lastname', 'client__firstname')

    # Calculate totals
    total_amount = billings.aggregate(total=Sum('total_amount'))['total'] or 0
    total_consumption = billings.aggregate(total=Sum('consumption'))['total'] or 0

    context = {
        'billings': billings,
        'month': month,
        'year': year,
        'month_name': datetime(year, month, 1).strftime('%B'),
        'total_amount': total_amount,
        'total_consumption': total_consumption,
        'billing_count': billings.count(),
    }

    return render(request, 'billing/monthly_report.html', context)

@login_required
def print_monthly_report(request):
    month = request.GET.get('month')
    year = request.GET.get('year')

    if not month or not year:
        current_date = datetime.now()
        month = current_date.month
        year = current_date.year
    else:
        month = int(month)
        year = int(year)

    billings = Billing.objects.filter(
        billing_month__month=month,
        billing_month__year=year
    ).select_related('client', 'client__category').order_by('client__lastname', 'client__firstname')

    # Calculate totals
    total_amount = billings.aggregate(total=Sum('total_amount'))['total'] or 0
    total_consumption = billings.aggregate(total=Sum('consumption'))['total'] or 0
    billing_count = billings.count()

    # Calculate average bill
    average_bill = total_amount / billing_count if billing_count > 0 else 0

    context = {
        'billings': billings,
        'month': month,
        'year': year,
        'month_name': datetime(year, month, 1).strftime('%B'),
        'total_amount': total_amount,
        'total_consumption': total_consumption,
        'billing_count': billing_count,
        'average_bill': average_bill,
        'current_date': datetime.now(),
    }

    return render(request, 'billing/print_monthly_report.html', context)

@login_required
def export_monthly_report_csv(request):
    """Export monthly report as CSV"""
    month = request.GET.get('month')
    year = request.GET.get('year')

    if not month or not year:
        current_date = datetime.now()
        month = current_date.month
        year = current_date.year
    else:
        month = int(month)
        year = int(year)

    billings = Billing.objects.filter(
        billing_month__month=month,
        billing_month__year=year
    ).select_related('client', 'client__category').order_by('client__lastname', 'client__firstname')

    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    month_name = datetime(year, month, 1).strftime('%B')
    filename = f'monthly_billing_report_{month_name}_{year}.csv'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)

    # Write header
    writer.writerow([
        'Client Code', 'Client Name', 'Category', 'Meter Number',
        'Previous Reading', 'Current Reading', 'Consumption (m³)',
        'Rate per m³', 'Amount', 'Penalty', 'Total Amount', 'Status',
        'Due Date', 'Paid Date'
    ])

    # Write data rows
    for billing in billings:
        writer.writerow([
            billing.client.code,
            billing.client.get_full_name(),
            billing.client.category.name,
            billing.client.meter_number,
            billing.previous_reading,
            billing.current_reading,
            billing.consumption,
            billing.rate_per_cubic_meter,
            billing.amount,
            billing.penalty,
            billing.total_amount,
            billing.get_status_display(),
            billing.due_date.strftime('%Y-%m-%d'),
            billing.paid_date.strftime('%Y-%m-%d') if billing.paid_date else ''
        ])

    # Write summary row
    total_amount = billings.aggregate(total=Sum('total_amount'))['total'] or 0
    total_consumption = billings.aggregate(total=Sum('consumption'))['total'] or 0

    writer.writerow([])  # Empty row
    writer.writerow(['SUMMARY'])
    writer.writerow(['Total Bills', billings.count()])
    writer.writerow(['Total Consumption', f'{total_consumption} m³'])
    writer.writerow(['Total Amount', f'₹{total_amount:,.2f}'])

    return response

@login_required
def export_monthly_report_json(request):
    """Export monthly report as JSON"""
    month = request.GET.get('month')
    year = request.GET.get('year')

    if not month or not year:
        current_date = datetime.now()
        month = current_date.month
        year = current_date.year
    else:
        month = int(month)
        year = int(year)

    billings = Billing.objects.filter(
        billing_month__month=month,
        billing_month__year=year
    ).select_related('client', 'client__category').order_by('client__lastname', 'client__firstname')

    # Prepare data
    billing_data = []
    for billing in billings:
        billing_data.append({
            'client_code': billing.client.code,
            'client_name': billing.client.get_full_name(),
            'category': billing.client.category.name,
            'meter_number': billing.client.meter_number,
            'previous_reading': float(billing.previous_reading),
            'current_reading': float(billing.current_reading),
            'consumption': float(billing.consumption),
            'rate_per_cubic_meter': float(billing.rate_per_cubic_meter),
            'amount': float(billing.amount),
            'penalty': float(billing.penalty),
            'total_amount': float(billing.total_amount),
            'status': billing.status,
            'due_date': billing.due_date.strftime('%Y-%m-%d'),
            'paid_date': billing.paid_date.strftime('%Y-%m-%d') if billing.paid_date else None
        })

    # Calculate totals
    total_amount = billings.aggregate(total=Sum('total_amount'))['total'] or 0
    total_consumption = billings.aggregate(total=Sum('consumption'))['total'] or 0

    data = {
        'report_info': {
            'month': month,
            'year': year,
            'month_name': datetime(year, month, 1).strftime('%B'),
            'generated_at': datetime.now().isoformat()
        },
        'summary': {
            'total_bills': billings.count(),
            'total_consumption': float(total_consumption),
            'total_amount': float(total_amount)
        },
        'billings': billing_data
    }

    response = HttpResponse(
        json.dumps(data, indent=2),
        content_type='application/json'
    )
    month_name = datetime(year, month, 1).strftime('%B')
    filename = f'monthly_billing_report_{month_name}_{year}.json'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    return response

@require_http_methods(["GET"])
def sync_meter_data(request, client_id):
    """
    API endpoint to sync meter data for a specific client
    """
    try:
        # Get client
        client = get_object_or_404(Client, pk=client_id)
        # Get user ID for smart meter API
        user_id = client.django_user_id # Assuming this field exists
        # Fetch meter data from smart meter API
        response = requests.get(f"{settings.SMART_METER_API_URL}/rest/v1/meter?user_id={user_id}&select=*")
        if response.status_code == 200:
            meter_data = response.json()
            # Process and save meter data
            # This is an example, adjust based on your API response
            if meter_data:
                latest_reading = meter_data[0] # Assuming the first one is the latest
                client.last_meter_reading = latest_reading.get('reading_value')
                client.last_meter_reading_date = latest_reading.get('reading_date')
                client.last_sync_date = datetime.now()
                client.save()
                return JsonResponse({'status': 'success', 'message': 'Meter data synced successfully.'})
            else:
                return JsonResponse({'status': 'no_data', 'message': 'No meter data found for this client.'})
        else:
            return JsonResponse({'status': 'error', 'message': 'Failed to fetch meter data from API.'}, status=500)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def sync_all_meters(request):
    """
    API endpoint to sync meter data for all clients
    """
    try:
        clients = Client.objects.filter(django_user_id__isnull=False)
        synced_count = 0
        for client in clients:
            user_id = client.django_user_id
            response = requests.get(f"{settings.SMART_METER_API_URL}/rest/v1/meter?user_id={user_id}&select=*")
            if response.status_code == 200:
                meter_data = response.json()
                if meter_data:
                    latest_reading = meter_data[0]
                    client.last_meter_reading = latest_reading.get('reading_value')
                    client.last_meter_reading_date = latest_reading.get('reading_date')
                    client.last_sync_date = datetime.now()
                    client.save()
                    synced_count += 1
        return JsonResponse({'status': 'success', 'message': f'Synced {synced_count} meters successfully.'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

@require_http_methods(["GET"])
@login_required
def get_latest_reading(request):
    """
    API to fetch the latest meter reading for a given client_id.
    Looks up local WaterUsageLogs first, then WaterMeter attributes.
    """
    client_id = request.GET.get('client_id')
    if not client_id:
        return JsonResponse({'status': 'error', 'message': 'Client ID required'}, status=400)
    
    try:
        from clients.models import Client
        client = Client.objects.get(pk=client_id)
        meter_number = client.meter_number
        
        # 1. Try to find the latest usage log for this meter
        from metering.models import WaterUsageLog
        latest_log = WaterUsageLog.objects.filter(device_id=meter_number).order_by('-reading_timestamp').first()
        
        reading = 0.0
        if latest_log:
            reading = latest_log.reading_accumulated_usage
        elif client.last_meter_reading:
            reading = client.last_meter_reading
            
        return JsonResponse({
            'status': 'success', 
            'reading': float(reading),
            'meter_number': meter_number
        })
    except Client.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Client not found'}, status=404)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
