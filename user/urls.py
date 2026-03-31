from django.contrib import admin
from django.urls import path
from . import views

urlpatterns = [
    #common urls
    path('home/',views.home , name='home'),
    path('',views.Login , name='Login'),
    path('logout/',views.logout , name='logout'),
    path('followDoctor/<int:id>/',views.followDoctor , name='followDoctor'),

    #doctor urls
    path('doctorRegister/',views.doctorRegister , name='doctorRegister'),
    path('doctorPostDetails/<int:id>/',views.doctorPostDetails , name='doctorPostDetails'),
    path('doctorPostAdd/',views.doctorPostAdd , name='doctorPostAdd'),
    path('doctorProfile/',views.doctorProfile , name='doctorProfile'),
    path('doctorDashboard/',views.doctorDashboard,name='doctorDashboard'),
    path('doctorUpdateProfile/',views.doctorUpdateProfile , name='doctorUpdateProfile'),
    path('doctorSearch/',views.doctorSearch , name='doctorSearch'),
    path('rejectAppointment/<int:id>/', views.rejectAppointment, name='rejectAppointment'),
    path('acceptAppointment/<int:id>/', views.acceptAppointment, name='acceptAppointment'),
    path('doctorAppointments/',views.doctorAppointments,name='doctorAppointments'), 
    path('doctorReviews/',views.doctorReviews,name='doctorReviews'),
    path('doctorMessages/',views.doctorMessages,name='doctorMessages'),
    path('doctorManageBlogs/',views.doctorManageBlogs,name='doctorManageBlogs'),


    #patient urls
    path('viewDoctorProfile/<int:id>/',views.viewDoctorProfile , name='viewDoctorProfile'),
    path('patientRegister/',views.patientRegister,name='patientRegister'),
    path('patientDashboard/',views.patientDashboard,name='patientDashboard'),
    path('patientDoctorsList/',views.patientDoctorsList,name='patientDoctorsList'),
    path('patientAppointments/',views.patientAppointments,name='patientAppointments'),
    path('patientMyAppointments/',views.patientMyAppointments,name='patientMyAppointments'),
    path('patientMedicalHistory/',views.patientMedicalHistory,name='patientMedicalHistory'),
    path('patientProfileUpdate/',views.patientProfileUpdate,name='patientProfileUpdate'),
    path('patientPostDetails/<int:id>/',views.patientPostDetails,name='patientPostDetails'),
    path('patientMessages/',views.patientMessages,name='patientMessages'),
    
    #ajax urls
    path('ajax/get_notifications/', views.get_unread_notifications, name='get_unread_notifications'),
    path('ajax/mark_notifications_read/', views.mark_notifications_read, name='mark_notifications_read'),
    path('ajax/send_message/', views.send_message, name='send_message'),
    path('ajax/get_chat_history/', views.get_chat_history, name='get_chat_history'),
]
