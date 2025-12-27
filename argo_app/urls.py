from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('api/dashboard/', views.get_dashboard_data, name='dashboard_data'),
    path('api/float/<str:float_id>/cycles/', views.get_float_cycles, name='float_cycles'),  # FIXES YOUR ERROR
    path('api/float/<str:float_id>/profile/', views.get_float_profile, name='float_profile'),
    path('api/float/<str:float_id>/details/', views.get_float_details, name='float_details'),
    path('api/float/<str:float_id>/trajectory/', views.get_float_trajectory, name='float_trajectory'),
    path("api/chatbot/", views.chatbot_view, name="chatbot"),
    path('api/float/<str:float_id>/derived-data/', views.get_derived_data, name='get_derived_data'),
    path("api/float/<str:float_id>/download/", views.download_float_data, name="download_float_data"),
    #path('api/float/<str:float_id>/bgc-profile/', views.get_bgc_float_profile, name='bgc_float_profile'),
    path('api/float/<int:float_id>/profile/', views.get_float_profile, name='float_profile'),
    path('api/float/<int:float_id>/derived/', views.get_derived_data, name='derived_data')
]
