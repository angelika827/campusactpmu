"""
URL configuration for campusact project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
import views

urlpatterns = [
    path('admin-django/', admin.site.urls),
    path('', views.home_redirect, name='home'),
    path('login/', views.login_view, name='login'),
    path('student/', views.student_view, name='student'),
    path('organizer/', views.organizer_view, name='organizer'),
    path('programmes/new/', views.new_programme_view, name='new_programme'),
    path('programmes/', views.programme_view, name='programme'),
    path('dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
]