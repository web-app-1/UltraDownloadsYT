from django.contrib import admin
from django.urls import path
from ultra import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.index, name='index'),
    path('start_download', views.start_download, name='start_download'),
    path('status', views.status, name='status'),
]
