from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout, get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import PermissionDenied
from django import forms
from .forms import UserRegistrationForm, SystemInfoForm
from .supabase_utils import supabase_manager
from .models import SystemInfo
import logging
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings

# ==============================================================================
# ROBUST IMPORTS FROM OTHER APPS
# ==============================================================================
User = get_user_model()
logger = logging.getLogger(__name__)

# Try to import Transaction
Transaction = None
for app in ['api', 'wallet', 'billing', 'metering']:
    try:
        module = __import__(f'{app}.models', fromlist=['Transaction'])
        candidate = getattr(module, 'Transaction', None)
        if candidate:
            Transaction = candidate
            logger.info(f"✅ Transaction model successfully imported from {app}.models")
            break
    except ImportError:
        continue
    except Exception as e:
        logger.warning(f"⚠️ Error importing from {app}.models: {e}")

if Transaction is None:
    logger.error("❌ CRITICAL: Transaction model could not be imported from any known app. The user detail page will not show transactions.")

# Try to import other models for user detail page
try:
    from metering.models import WaterUsageLog, WaterMeter
except ImportError:
    WaterUsageLog = None
    WaterMeter = None
    logger.warning("Could not import WaterUsageLog or WaterMeter from metering")

try:
    from billing.models import Billing
except ImportError:
    Billing = None
    logger.warning("Could not import Billing from billing")

try:
    from clients.models import Client
except ImportError:
    Client = None
    logger.warning("Could not import Client from clients")

# ==============================================================================
# AUTHENTICATION MIXINS & HELPERS
# ==============================================================================

class StaffOrAdminRequiredMixin(UserPassesTestMixin):
    """Mixin to require staff or admin user type"""
    def test_func(self):
        return (self.request.user.is_authenticated and
                hasattr(self.request.user, 'user_type') and
                self.request.user.user_type in ['staff', 'admin'])

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect('accounts:login')
        raise PermissionDenied("You don't have permission to access this page.")


class AdminRequiredMixin(UserPassesTestMixin):
    """Mixin to require admin user type"""
    def test_func(self):
        return (self.request.user.is_authenticated and
                hasattr(self.request.user, 'user_type') and
                self.request.user.user_type == 'admin')

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect('accounts:login')
        raise PermissionDenied("You don't have permission to access this page.")


def is_admin(user):
    """Check if user is admin"""
    return user.is_authenticated and user.user_type == 'admin'


# ==============================================================================
# ADMIN USER CREATION FORM
# ==============================================================================

class AdminUserCreationForm(forms.ModelForm):
    """Form for admin to create new users"""
    password = forms.CharField(
        widget=forms.PasswordInput,
        min_length=8,
        help_text="Minimum 8 characters"
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput,
        help_text="Enter the same password as above"
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'user_type', 'phone']

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match")

        username = cleaned_data.get("username")
        if username and User.objects.filter(username=username).exists():
            raise forms.ValidationError("Username already exists")

        email = cleaned_data.get("email")
        if email and User.objects.filter(email=email).exists():
            raise forms.ValidationError("Email already exists")

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


# ==============================================================================
# PUBLIC VIEWS (unchanged)
# ==============================================================================

def register_view(request):
    """User registration view"""
    if request.user.is_authenticated:
        return redirect('dashboard:home')
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                logger.info(f"New user registered: {user.username} ({user.email})")
                messages.success(
                    request,
                    f'Registration successful! Welcome {user.get_full_name()}. '
                    f'Your account has been created as a default user. Please login to continue.'
                )
                return redirect('accounts:login')
            except Exception as e:
                logger.error(f"Registration error: {str(e)}")
                messages.error(request, 'An error occurred during registration. Please try again.')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserRegistrationForm()
    return render(request, 'accounts/register.html', {'form': form, 'title': 'Register'})


def login_view(request):
    """User login view"""
    if request.user.is_authenticated:
        return redirect('dashboard:home')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {user.get_full_name()}!')
                next_page = request.GET.get('next')
                if next_page:
                    return redirect(next_page)
                return redirect('dashboard:home')
            else:
                messages.error(request, 'Invalid username or password.')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form, 'title': 'Login'})


@login_required
def logout_view(request):
    """User logout view"""
    if request.method == 'POST':
        user_name = request.user.get_full_name()
        logout(request)
        messages.success(request, f'Goodbye {user_name}! You have been logged out successfully.')
        return redirect('accounts:login')
    return redirect('dashboard:home')


@login_required
def profile_view(request):
    """User profile view"""
    return render(request, 'accounts/profile.html', {
        'title': 'My Profile',
        'user': request.user
    })


# ==============================================================================
# ADMIN USER MANAGEMENT VIEWS
# ==============================================================================

@login_required
@user_passes_test(is_admin)
def create_user_view(request):
    """Admin view to create new users"""
    if request.method == 'POST':
        form = AdminUserCreationForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                logger.info(f"Admin {request.user.username} created new user: {user.username} ({user.email})")
                try:
                    supabase_manager.sync_user_to_supabase(user)
                    logger.info(f"New user {user.username} synced to Supabase")
                except Exception as e:
                    logger.error(f"Failed to sync new user to Supabase: {str(e)}")
                messages.success(request, f'User {user.get_full_name()} created successfully!')
                return redirect('accounts:user_list')
            except Exception as e:
                logger.error(f"Error creating user: {str(e)}")
                messages.error(request, f'An error occurred while creating the user: {str(e)}')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = AdminUserCreationForm()
    return render(request, 'accounts/create_user.html', {
        'title': 'Create New User',
        'form': form,
        'user_types': User.USER_TYPE_CHOICES
    })


@login_required
@user_passes_test(is_admin)
def user_list_view(request):
    """Admin view to list all users"""
    search_query = request.GET.get('search', '')
    user_type_filter = request.GET.get('user_type', '')
    users = User.objects.all().order_by('-date_joined')
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    if user_type_filter:
        users = users.filter(user_type=user_type_filter)
    paginator = Paginator(users, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'accounts/user_list.html', {
        'title': 'User Management',
        'page_obj': page_obj,
        'search_query': search_query,
        'user_type_filter': user_type_filter,
        'user_types': User.USER_TYPE_CHOICES
    })


@login_required
@user_passes_test(is_admin)
@require_http_methods(["POST"])
def update_user_type(request, user_id):
    """Admin view to update user type and status"""
    try:
        user = get_object_or_404(User, id=user_id)
        new_user_type = request.POST.get('user_type')
        new_status = request.POST.get('is_active')
        changes_made = []
        if new_user_type and new_user_type in dict(User.USER_TYPE_CHOICES):
            old_type = user.get_user_type_display()
            user.user_type = new_user_type
            new_type = dict(User.USER_TYPE_CHOICES)[new_user_type]
            changes_made.append(f'role changed from {old_type} to {new_type}')
            logger.info(f"User {user.username} type changed from {old_type} to {new_type} by {request.user.username}")
        if new_status is not None:
            new_active_status = new_status.lower() == 'true'
            if user.is_active != new_active_status:
                old_status = 'Active' if user.is_active else 'Inactive'
                user.is_active = new_active_status
                new_status_text = 'Active' if new_active_status else 'Inactive'
                changes_made.append(f'status changed from {old_status} to {new_status_text}')
                logger.info(f"User {user.username} status changed from {old_status} to {new_status_text} by {request.user.username}")
        if changes_made:
            user.save()
            try:
                supabase_manager.sync_user_to_supabase(user)
                logger.info(f"User {user.username} synced to Supabase after updates")
            except Exception as e:
                logger.error(f"Failed to sync user to Supabase: {str(e)}")
            changes_text = ' and '.join(changes_made)
            return JsonResponse({'success': True, 'message': f'User {user.get_full_name()} {changes_text} successfully.'})
        else:
            return JsonResponse({'success': False, 'message': 'No valid changes provided.'})
    except Exception as e:
        logger.error(f"Error updating user: {str(e)}")
        return JsonResponse({'success': False, 'message': 'An error occurred while updating user details.'})


@login_required
@user_passes_test(is_admin)
@require_http_methods(["POST"])
def delete_user(request, user_id):
    """Admin view to delete a user"""
    try:
        user = get_object_or_404(User, id=user_id)
        if user == request.user:
            return JsonResponse({'success': False, 'message': 'You cannot delete your own account.'})
        if user.is_superuser:
            return JsonResponse({'success': False, 'message': 'Superuser accounts cannot be deleted.'})
        username = user.username
        full_name = user.get_full_name()
        try:
            supabase_manager.delete_user_from_supabase(user.id)
            logger.info(f"User {username} deleted from Supabase")
        except Exception as e:
            logger.error(f"Failed to delete user from Supabase: {str(e)}")
        user.delete()
        logger.info(f"User {username} deleted by {request.user.username}")
        return JsonResponse({'success': True, 'message': f'User {full_name} has been deleted successfully.'})
    except Exception as e:
        logger.error(f"Error deleting user: {str(e)}")
        return JsonResponse({'success': False, 'message': 'An error occurred while deleting the user.'})


@login_required
@user_passes_test(is_admin)
def system_info_view(request):
    """System information view and settings"""
    system_info, created = SystemInfo.objects.get_or_create(pk=1)
    if request.method == 'POST':
        form = SystemInfoForm(request.POST, instance=system_info)
        if form.is_valid():
            form.save()
            messages.success(request, 'System information updated successfully!')
            return redirect('accounts:system_info')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = SystemInfoForm(instance=system_info)
    return render(request, 'accounts/system_info.html', {
        'title': 'System Settings',
        'form': form,
        'system_info': system_info
    })


# ==============================================================================
# ENHANCED USER DETAIL VIEW (with all activities) - FIXED
# ==============================================================================

@login_required
@user_passes_test(is_admin)
def user_detail_view(request, user_id):
    """Admin view to see user details and all activities (transactions, usage, billing, meters)"""
    user = get_object_or_404(User, id=user_id)

    # Transactions
    transactions = []
    if Transaction:
        try:
            transactions = Transaction.objects.filter(user=user).order_by('-created_at')[:20]
        except Exception as e:
            logger.error(f"Error fetching transactions for user {user_id}: {e}")

    # Water Usage Logs
    usage_logs = []
    if WaterUsageLog:
        try:
            usage_logs = WaterUsageLog.objects.filter(user=user).order_by('-created_at')[:20]
        except Exception as e:
            logger.error(f"Error fetching usage logs for user {user_id}: {e}")

    # Billing Records - fixed: get clients for the user, then billings
    billing_records = []
    if Billing and Client:
        try:
            # Get all client IDs associated with this user
            client_ids = Client.objects.filter(django_user_id=user.id).values_list('id', flat=True)
            if client_ids:
                billing_records = Billing.objects.filter(client_id__in=client_ids).order_by('-created_at')[:20]
        except Exception as e:
            logger.error(f"Billing lookup failed for user {user_id}: {e}")

    # Water Meters
    water_meters = []
    if WaterMeter:
        try:
            water_meters = WaterMeter.objects.filter(user=user).order_by('-added_at')
        except Exception as e:
            logger.error(f"Error fetching water meters for user {user_id}: {e}")

    return render(request, 'accounts/user_detail.html', {
        'title': f'User Details: {user.get_full_name()}',
        'viewed_user': user,
        'transactions': transactions,
        'usage_logs': usage_logs,
        'billing_records': billing_records,
        'water_meters': water_meters,
    })

# ==============================================================================
# USER TRANSACTIONS FULL LIST
# ==============================================================================

@login_required
@user_passes_test(is_admin)
def user_transactions(request, user_id):
    """Admin view to see all transactions of a user"""
    user = get_object_or_404(User, id=user_id)
    transactions = Transaction.objects.filter(user=user).order_by('-created_at')
    return render(request, 'accounts/user_transactions.html', {
        'user': user,
        'transactions': transactions,
    })


# ==============================================================================
# ADMIN PASSWORD RESET ACTIONS
# ==============================================================================

@login_required
@user_passes_test(is_admin)
def admin_send_password_reset(request, user_id):
    """Send password reset email to the user"""
    user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        if user.email:
            form = PasswordResetForm({'email': user.email})
            if form.is_valid():
                form.save(
                    request=request,
                    use_https=request.is_secure(),
                    email_template_name='accounts/password_reset_email.html',
                    subject_template_name='accounts/password_reset_subject.txt',
                )
                messages.success(request, f'Password reset email sent to {user.email}')
            else:
                messages.error(request, 'User has no valid email address.')
        else:
            messages.error(request, 'User has no email address.')
    return redirect('accounts:user_detail', user_id=user.id)


@login_required
@user_passes_test(is_admin)
def admin_reset_password(request, user_id):
    """Admin directly sets a new password for the user"""
    user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        if new_password and confirm_password and new_password == confirm_password:
            if len(new_password) >= 8:
                user.set_password(new_password)
                user.save()
                messages.success(request, f'Password for {user.get_full_name()} has been reset.')
            else:
                messages.error(request, 'Password must be at least 8 characters.')
        else:
            messages.error(request, 'Passwords do not match.')
    return redirect('accounts:user_detail', user_id=user.id)