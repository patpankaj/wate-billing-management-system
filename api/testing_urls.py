from django.urls import path
from . import testing_views

urlpatterns = [
    path('setup-user', testing_views.setup_test_user, name='setup_test_user'),
    path('setup-meter', testing_views.setup_test_meter, name='setup_test_meter'),
    path('simulate-usage', testing_views.simulate_usage, name='simulate_usage'),
    path('results/<int:user_id>', testing_views.get_test_results, name='get_test_results'),
]
