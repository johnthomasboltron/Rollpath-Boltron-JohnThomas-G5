from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Registration
    path("register/", views.register, name="register"),

    # Login
    path("login/", auth_views.LoginView.as_view(template_name="accounts/login.html"), name="login"),

    # Logout
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),

    # General dashboard
    path("dashboard/", views.dashboard, name="dashboard"),

    # Role-based dashboards
    path("dashboard/creator/", views.creator_dashboard, name="creator_dashboard"),
    path("dashboard/tester/", views.tester_dashboard, name="tester_dashboard"),
    path("dashboard/admin/", views.admin_dashboard, name="admin_dashboard"),
    path("dashboard/admin/users/", views.admin_user_list, name="admin_user_list"),
    path("dashboard/admin/levels/", views.admin_level_list, name="admin_level_list"),
    path("dashboard/admin/levels/<int:level_id>/unpublish/", views.admin_unpublish_level, name="admin_unpublish_level"),
    path("dashboard/admin/users/<int:user_id>/toggle-status/", views.admin_toggle_user_status, name="admin_toggle_user_status"),
    path("profile/", views.profile, name="profile"),
]