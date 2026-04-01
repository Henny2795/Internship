from django.shortcuts import render,redirect
from django.db.models import Avg, Count
from datetime import datetime as dt, date
import datetime
from django.http import JsonResponse, HttpResponseBadRequest
from . models import *
def home(request):
    user_id = request.session.get('user_id')

    is_following_anyone = False
    user = None
    c = None
    is_patient = False

    if user_id:
        user = tblUser.objects.filter(userID=user_id).first()
        if user:
            c = tblClient.objects.filter(userID=user.userID).first()
            if c:
                is_patient = True

    if is_patient:
        # User jo doctors ko follow karta hai unki list
        followed = tblFollow.objects.filter(userID=user).values_list('doctorID', flat=True)
        if followed.exists():
            is_following_anyone = True
            blogs = tblDoctorPost.objects.filter(doctorID__in=followed).order_by('-createDT')
        else:
            is_following_anyone = False
            blogs = tblDoctorPost.objects.none()
    else:
        # Doctors or non-logged-in users see all blogs
        blogs = tblDoctorPost.objects.all().order_by('-createDT')

    search_query = request.GET.get('search', '').strip()
    if search_query:
        blogs = blogs.filter(
            models.Q(title__icontains=search_query) |
            models.Q(description__icontains=search_query) |
            models.Q(doctorID__subcategoryID__subcategoryName__icontains=search_query)
        )

    c = None
    is_patient = False
    if user:
        c = tblClient.objects.filter(userID=user.userID).first()
        if c:
            is_patient = True
    if is_patient:
        base_template = 'patient_base.html'
    else:
        base_template = 'base.html'

    data = {
        'blogs': blogs,
        'is_following_anyone': is_following_anyone,
        'recent_posts':tblDoctorPost.objects.all().order_by('-createDT')[:5],
        'user':user,
        'client':c,
        'base_template': base_template,
        'is_patient': is_patient,
        'search_query': search_query,
    }
    return render(request, 'home.html', data)
# Create your views here.

def Login(request):
    # Agar user pehle se login hai toh dashboard par bhejo
    if request.session.get('user_id'):
        if request.session.get('isDoctor'):
            return redirect(doctorDashboard)
        else:
            return redirect(patientDashboard)

    if request.POST.get('btnLogin'):
        email=request.POST.get('emailaddress')
        password=request.POST.get('password')
        u=tblUser.objects.filter(email=email,password=password).first()

        if u == None:
            data={"msg":"invalid credentials"}
            return render(request,'Login.html',data)
        elif not u.IsDoctor:
            c=tblClient.objects.filter(userID=u).first()
            if c:
                request.session['isDoctor']=False
                request.session['user_id']=u.userID
                request.session['user_name']=u.userName
                request.session['profilePic']=u.profilePic.url
                request.session['email']=u.email
                request.session['clientID']=c.clientID  
                return redirect(patientDoctorsList)
            else:
                data={"msg":"Client record not found"}
                return render(request,'Login.html',data)
        else:
            d=tblDoctor.objects.filter(userID=u).first()
            if d:
                request.session['isDoctor']=True
                request.session['user_id']=u.userID
                request.session['user_name']=u.userName
                request.session['profilePic']=u.profilePic.url
                request.session['doctorID']=d.doctorID
                request.session['displayName']=d.displayName
                # request.session['subcategory']=d.subcategoryID.subcategoryName
                return redirect(doctorDashboard)
            else:
                data={"msg":"Doctor record not found"}
                return render(request,'Login.html',data)

    return render(request,'Login.html')

def doctorRegister(request):
    data={
        'cities':tblCity.objects.all(),
        'subcategories':tblSubcategory.objects.all()
    }
    if request.POST.get('btnRegister'):
        name=request.POST.get('uname')
        password=request.POST.get('password')
        datetime=request.POST.get('dob')
        profile=request.FILES.get('profile')
        email=request.POST.get('email')
        contact=request.POST.get('contact')
        city=request.POST.get('city')
        isDoctor= True
        u=tblUser.objects.filter(email=email).first()
        if u:
            data={"msg":"Email already exists"}
            return render(request,'doctor_register.html',data)
        else:
            user=tblUser(None,name,password,datetime,profile,email,contact,city,isDoctor)
            user.save()

            if isDoctor:
                isDoctor = True
                subcategory=request.POST.get('subcategory')
                bio=request.POST.get('bio')
                mode=request.POST.get('mode')
                dname=request.POST.get('displayName')
                dcontact=request.POST.get('displayContact')
                daddress=request.POST.get('displayAddress')
                document=request.FILES.get('document')
                licenseNo=request.POST.get('licenseNo')
                experience=request.POST.get('yearOfExperience')
                d=tblDoctor(None,user.userID,dname,dcontact,bio,subcategory,daddress,experience,licenseNo,document,mode)
                d.save()
                docImage=tblDoctorImages(None,d.doctorID,profile)
                docImage.save()
                return redirect(Login)
            else:
                isDoctor = False


        return redirect(Login)    
    return render(request,'doctor_register.html',data)

def doctorProfile(request):
    doctor_id=request.session['doctorID']
    blogs=tblDoctorPost.objects.filter(doctorID=doctor_id)
    blog_count=blogs.count()
    doctor = tblDoctor.objects.filter(doctorID=doctor_id).first()
    follower_count = tblFollow.objects.filter(doctorID=doctor).count() if doctor else 0
    review_count = tblReview.objects.filter(doctorID=doctor).count() if doctor else 0
    avg_rating_dict = tblReview.objects.filter(doctorID=doctor).aggregate(Avg('rating'))
    avg_rating = round(avg_rating_dict['rating__avg'] or 0.0, 1)
    if request.method == 'POST' and request.FILES.get('image'):
        image = request.FILES.get('image')
        tblDoctorAttachment.objects.create(doctorID=doctor, attachment=image)
        return redirect(doctorProfile)

    doctor_images = tblDoctorImages.objects.filter(doctorID=doctor_id)
    doctor_attachments = tblDoctorAttachment.objects.filter(doctorID=doctor_id)
    data={
        "blogs":blogs,
        "blog_count":blog_count,
        "follower_count":follower_count,
        "review_count":review_count,
        "avg_rating":avg_rating,
        "doctor_images": doctor_images,
        "doctor_attachments": doctor_attachments
    }
    return render(request,'doctor_profile.html',data)

def doctorPostDetails(request,id):
    # Determine if logged-in user is patient or doctor
    user_id = request.session.get('user_id')
    user = None
    is_patient = False
    if user_id:
        user = tblUser.objects.filter(userID=user_id).first()
        if user:
            c = tblClient.objects.filter(userID=user.userID).first()
            if c:
                is_patient = True
    
    if is_patient:
        base_template = 'patient_base.html'
    else:
        base_template = 'base.html'

    data={
        "blogs":tblDoctorPost.objects.filter(doctorPostID=id),
        'comments':tblComments.objects.filter(doctorPostID=id, parent=None).order_by('-createdDT'),
        'base_template': base_template,
        'is_patient': is_patient,
    }
    if request.POST.get('btnComment'):
        comment=request.POST.get('comment')
        parent_id=request.POST.get('parent_id')
        user_id=request.session['user_id']
        post=tblDoctorPost.objects.filter(doctorPostID=id).first()
        user=tblUser.objects.filter(userID=user_id).first()
        if user_id:
            parent_obj=None
            if parent_id:
                parent_obj=tblComments.objects.filter(commentsID=parent_id).first()
            new_comment=tblComments(
                comment=comment,
                userID=user,
                doctorPostID=post,
                parent=parent_obj
            )
            new_comment.save()
            return redirect('doctorPostDetails', id=id)
    return render(request,'doctor_post_details.html',data)

def doctorPostAdd(request):
    if request.POST.get('btnAddBlog'):
        title=request.POST.get('title')
        description=request.POST.get('description')
        profile=request.FILES.get('profile')
        
        user_id=request.session['user_id']
        if user_id:
            try:
                doctor=tblDoctor.objects.filter(userID=user_id).first()
                post=tblDoctorPost(None,doctor.doctorID,title,description,profile)
                post.save()
                return redirect('doctorPostDetails', id=post.doctorPostID)
            except:
                print("Doctor not found")
    data={
        'blogs':tblDoctorPost.objects.all()
    }
    return render(request,'doctor_post_add.html',data)

def patientRegister(request):
    data={
        'cities':tblCity.objects.all()
    }
    if request.POST.get('btnPRegister'):
        name=request.POST.get('uname')
        password=request.POST.get('password')
        profile=request.FILES.get('profile')
        email=request.POST.get('email')
        contact=request.POST.get('contact')
        city=request.POST.get('city')
        isDoctor= False
        u=tblUser.objects.filter(email=email).first()
        if u:
            data={"msg":"Email already exists"}
            return render(request,'pateient_register.html',data)
        else:
            user=tblUser(None,name,password,None,profile,email,contact,city,isDoctor)
            user.save()

            if isDoctor == False:
                desc=request.POST.get('description')
                dob=request.POST.get('dob')
                gender=request.POST.get('gender')
                bloodGroup=request.POST.get('bloodGroup')
                address=request.POST.get('address')
                patient=tblClient(None,user.userID,name,desc,address,dob,gender,bloodGroup)
                patient.save()
                return redirect(Login)
    return render(request,'pateient_register.html',data)

def logout(requset):
    requset.session.flush()
    return redirect(Login)

def doctorSearch(request):
    if 'user_id' not in request.session:
        return redirect('Login')
    
    query = request.POST.get('q', '') or request.GET.get('q', '')
    city_id = request.POST.get('city', '') or request.GET.get('city', '')
    subcategory_id = request.POST.get('subcategory', '') or request.GET.get('subcategory', '')
    rating_filter = request.POST.get('rating', '') or request.GET.get('rating', '')
    doctors = tblDoctor.objects.all()
    
    logged_in_user_id = request.session.get('user_id')
    if logged_in_user_id:
        logged_in_doctor = tblDoctor.objects.filter(userID=logged_in_user_id).first()
        if logged_in_doctor:
            doctors = doctors.exclude(doctorID=logged_in_doctor.doctorID)
            
    
    if query:
        doctors = doctors.filter(displayName__icontains=query)
    
    if city_id:
        doctors = doctors.filter(userID__cityID=city_id)
        
    if subcategory_id:
        doctors = doctors.filter(subcategoryID=subcategory_id)

    # Annotate doctors with their average rating
    doctors = doctors.annotate(avg_rating=Avg('tblreview__rating'))

    if rating_filter:
        try:
            rating_val = float(rating_filter)
            # Filter where avg_rating is not None AND >= rating_val
            doctors = doctors.filter(avg_rating__isnull=False, avg_rating__gte=rating_val)
        except ValueError:
            pass
    
    data = {
        'doctors': doctors,
        'query': query,
        'selected_city': city_id,
        'selected_cat': subcategory_id,
        'selected_rating': rating_filter,
        'cities': tblCity.objects.all(),
        'subcategories': tblSubcategory.objects.all()
    }
    return render(request, 'doctor_search.html', data)
def followDoctor(request, id):
    if 'user_id' not in request.session:
        return redirect('Login')

    user_id = request.session['user_id']
    user = tblUser.objects.filter(userID=user_id).first()
    doctor = tblDoctor.objects.filter(doctorID=id).first()

    if user and doctor:
        existing = tblFollow.objects.filter(userID=user, doctorID=doctor).first()
        if existing:
            existing.delete()   # Unfollow
        else:
            tblFollow.objects.create(userID=user, doctorID=doctor)  # Follow

    return redirect('home')

def viewDoctorProfile(request, id):
    user_id = request.session.get('user_id')
    doctor = tblDoctor.objects.filter(doctorID=id).first()
    doctor_attachments = tblDoctorAttachment.objects.filter(doctorID=id)
    
    # Check if user has already reviewed this doctor
    has_reviewed = False
    if user_id:
        has_reviewed = tblReview.objects.filter(doctorID=id, userID=user_id).exists()
    
    if request.POST.get('btnReview'):
        if not has_reviewed:
            review_text = request.POST.get('message')
            rating = request.POST.get('rating')
            r = tblReview(doctorID_id=id, userID_id=user_id, rating=rating, review=review_text)
            r.save()
            return redirect('viewDoctorProfile', id=id)
    
    rating=tblReview.objects.filter(doctorID=id, userID=user_id).first()
    
    # Calculate average rating
    avg_rating_dict = tblReview.objects.filter(doctorID=id).aggregate(Avg('rating'))
    avg_rating = avg_rating_dict['rating__avg'] or 0.0


    user_id = request.session['user_id']
    user = tblUser.objects.filter(userID=user_id).first()
    is_followed = False
    if user and doctor:
        is_followed = tblFollow.objects.filter(userID=user, doctorID=doctor).exists()

    follower_count = tblFollow.objects.filter(doctorID=doctor).count() if doctor else 0

    # Check if logged-in user is the doctor themselves
    is_own_profile = request.session.get('isDoctor') and request.session.get('doctorID') == id

    blogs = tblDoctorPost.objects.filter(doctorID=id).order_by('-createDT')
    blog_count = blogs.count()
    
    # Get posts that have a thumbnail image
    image_posts = blogs.exclude(thumbnail='')

    reviews_qs = tblReview.objects.filter(doctorID=id).order_by('-createdDT')
    review_count = reviews_qs.count()

    doctor_images = tblDoctorImages.objects.filter(doctorID=id)
    data = {
        "doctor": doctor,
        "blogs": blogs,
        "image_posts": image_posts,
        "reviews": reviews_qs,
        "is_followed": is_followed,
        "follower_count": follower_count,
        "is_own_profile": is_own_profile,
        "blog_count": blog_count,
        "has_reviewed": has_reviewed,
        "avg_rating": round(avg_rating, 1), # rounding to 1 decimal place
        "review_count": review_count,
        "doctor_images": doctor_images,
        "doctor_attachments": doctor_attachments
    }

    # Determine base template based on whether viewer is a logged-in patient or doctor
    is_patient = False
    base_template = 'base.html'  # Default for doctors or non-logged individuals
    
    if request.session.get('user_id'):
        if request.session.get('isDoctor') == False:
            # Explicitly checking for False ensures it's a patient session
            is_patient = True
            base_template = 'patient_base.html'

    data.update({
        'base_template': base_template,
        'is_patient': is_patient
    })

    return render(request, 'patient_view_profile.html', data)

def doctorUpdateProfile(request):
    if 'user_id' not in request.session:
        return redirect('Login')
    
    user_id = request.session['user_id']
    user = tblUser.objects.filter(userID=user_id).first()
    doctor = tblDoctor.objects.filter(userID=user_id).first()
    subcategories = tblSubcategory.objects.all()
    
    if request.POST.get('btnUpdate'):
        # 1. Update User related fields
        user.email = request.POST.get('email')
        
        # Handle Profile Picture
        profile = request.FILES.get('profile')
        if profile:
            user.profilePic = profile
            user.save()
            # Update session with new profile pic url
            request.session['profilePic'] = user.profilePic.url
        else:
            user.save()
            
        # 2. Update Doctor related fields
        doctor.displayName = request.POST.get('displayName')
        doctor.displayContact = request.POST.get('contact')
        doctor.displayAddress = request.POST.get('address')
        doctor.bio = request.POST.get('bio')
        
        # Update Specialization
        sc_id = request.POST.get('subcategory')
        if sc_id:
            sc_obj = tblSubcategory.objects.filter(subcategoryID=sc_id).first()
            if sc_obj:
                doctor.subcategoryID = sc_obj
        
        doctor.save()
        
        # Update session with new display name
        request.session['displayName'] = doctor.displayName
        
        return redirect('doctorProfile')
    
    data = {
        "user": user,
        "doctor": doctor,
        "subcategories": subcategories
    }
    return render(request,'doctor_update_profile.html',data)

def doctorDashboard(request):
    if 'doctorID' not in request.session:
        return redirect('Login')
    
    doctor_id = request.session['doctorID']
    user_id = request.session['user_id']
    doctor = tblDoctor.objects.filter(doctorID=doctor_id).first()

    today = date.today()

    # All appointments for this doctor
    all_appointments = tblAppointment.objects.filter(doctorID=doctor_id)

    # Today's appointments
    today_appointments = all_appointments.filter(appointmentDate=today).order_by('appointmentTime')
    todays_appointments_count = today_appointments.count()

    # Total unique patients
    total_patients_count = all_appointments.values('clientID').distinct().count()

    # Upcoming (pending) appointments
    upcoming_appointments_count = all_appointments.filter(isAccepted=False, isRejected=False).count()
    upcoming_appointments = all_appointments.filter(isAccepted=False, isRejected=False).order_by('appointmentDate', 'appointmentTime')[:5]

    # Completed appointments
    completed_appointments_count = all_appointments.filter(isAccepted=True).count()

    # Recent patients — unique clients from all appointments, most recent first
    recent_client_ids = (
        all_appointments.order_by('-appointmentDate', '-appointmentTime')
        .values_list('clientID', flat=True)
    )
    seen = set()
    unique_client_ids = []
    for cid in recent_client_ids:
        if cid not in seen:
            seen.add(cid)
            unique_client_ids.append(cid)
        if len(unique_client_ids) >= 5:
            break
    recent_patients = [tblClient.objects.filter(clientID=cid).first() for cid in unique_client_ids]

    # Doctor's notifications (from their user account)
    notifications = tblnotification.objects.filter(userID=user_id).order_by('-createdDT')[:5]

    # Weekly schedule
    weekly_schedule = tblDoctorSchedule.objects.filter(doctorID=doctor_id).order_by('day_of_week')
    today_weekday = today.weekday()  # 0=Monday … 6=Sunday

    data = {
        "doctor": doctor,
        "today_appointments": today_appointments,
        "todays_appointments_count": todays_appointments_count,
        "total_patients_count": total_patients_count,
        "upcoming_appointments_count": upcoming_appointments_count,
        "upcoming_appointments": upcoming_appointments,
        "completed_appointments_count": completed_appointments_count,
        "recent_patients": recent_patients,
        "notifications": notifications,
        "weekly_schedule": weekly_schedule,
        "today_weekday": today_weekday,
    }

    return render(request, 'doctor_dashboard.html', data)

def doctorAppointments(request):
    if 'doctorID' not in request.session:
        return redirect('Login')
    doctor_id=request.session['doctorID']
    appointments=tblAppointment.objects.filter(doctorID=doctor_id)
    data={
        "doctor":tblDoctor.objects.filter(doctorID=doctor_id).first(),
        "Appointments":appointments
    }        
    return render(request,'doctor_myAppointments.html',data)

def acceptAppointment(request, id):
    if 'doctorID' not in request.session:
        return redirect('Login')
    
    appointment = tblAppointment.objects.filter(appointmentID=id).first()
    if appointment:
        appointment.isAccepted = True
        appointment.isRejected = False
        appointment.save()
        
        # Create a notification for the patient
        doctor = appointment.doctorID
        patient_user = appointment.clientID.userID
        app_date = appointment.appointmentDate.strftime("%b %d, %Y")
        app_time = appointment.appointmentTime.strftime("%I:%M %p")
        message = f"Dr. {doctor.displayName} accepted your appointment on {app_date} at {app_time}."
        
        tblnotification.objects.create(
            userID=patient_user,
            message=message,
            isRead=False
        )
    
    return redirect('doctorAppointments')

def rejectAppointment(request, id):
    if 'doctorID' not in request.session:
        return redirect('Login')
    
    appointment = tblAppointment.objects.filter(appointmentID=id).first()
    if appointment:
        appointment.isAccepted = False
        appointment.isRejected = True
        appointment.save()

        # Create a notification for the patient
        doctor = appointment.doctorID
        patient_user = appointment.clientID.userID
        app_date = appointment.appointmentDate.strftime("%b %d, %Y")
        message = f"Dr. {doctor.displayName} rejected your appointment request for {app_date}."
        
        tblnotification.objects.create(
            userID=patient_user,
            message=message,
            isRead=False
        )
    
    return redirect('doctorAppointments')

def patientDashboard(request):
    if 'user_id' not in request.session:
        return redirect('Login')
    
    user_id = request.session.get('user_id')
    is_following_anyone = False
    blogs = tblDoctorPost.objects.none()

    if user_id:
        user = tblUser.objects.filter(userID=user_id).first()
        if user:
            # Get list of doctor IDs that this user follows
            followed_doctor_ids = tblFollow.objects.filter(userID=user).values_list('doctorID', flat=True)
            if followed_doctor_ids.exists():
                is_following_anyone = True
                blogs = tblDoctorPost.objects.filter(doctorID__in=followed_doctor_ids).order_by('-createDT')
            else:
                is_following_anyone = False
                blogs = tblDoctorPost.objects.none()
    else:
        blogs = tblDoctorPost.objects.none()

    data = {
        'blogs': blogs,
        'is_following_anyone': is_following_anyone,
        'recent_posts': tblDoctorPost.objects.all().order_by('-createDT')[:5]
    }
    return render(request, 'patient_dashboard.html', data)

def patientDoctorsList(request):   
    search_query = request.GET.get('search_query', '').strip()
    subcategory_id = request.GET.get('subcategory', '').strip()
    city_id = request.GET.get('city', '').strip()
    experience_filter = request.GET.get('experience', '').strip()
    rating_filter = request.GET.get('rating', '').strip()
    mode_filter = request.GET.get('mode', '').strip()
    sort_by = request.GET.get('sort', '').strip()
    
    doctors = tblDoctor.objects.all()
    
    # Search query filter — name, specialization, city, bio
    if search_query:
        doctors = doctors.filter(
            models.Q(displayName__icontains=search_query) |
            models.Q(subcategoryID__subcategoryName__icontains=search_query) |
            models.Q(userID__cityID__cityName__icontains=search_query) |
            models.Q(bio__icontains=search_query)
        )
    
    # Subcategory (Specialization) filter
    if subcategory_id:
        doctors = doctors.filter(subcategoryID=subcategory_id)
    
    # City filter
    if city_id:
        doctors = doctors.filter(userID__cityID=city_id)
    
    # Experience filter
    if experience_filter:
        if experience_filter == '1-5':
            doctors = doctors.filter(yearOfExperience__gte=1, yearOfExperience__lte=5)
        elif experience_filter == '5-10':
            doctors = doctors.filter(yearOfExperience__gte=5, yearOfExperience__lte=10)
        elif experience_filter == '10+':
            doctors = doctors.filter(yearOfExperience__gte=10)
    
    # Mode filter (1=Online, 2=Offline, 3=Both)
    if mode_filter:
        try:
            doctors = doctors.filter(mode=int(mode_filter))
        except ValueError:
            pass
    
    # Annotate average rating for each doctor
    doctors = doctors.annotate(avg_rating=Avg('tblreview__rating'))
    
    # Rating filter
    if rating_filter:
        try:
            rating_val = float(rating_filter)
            doctors = doctors.filter(avg_rating__isnull=False, avg_rating__gte=rating_val)
        except ValueError:
            pass
    
    # Sorting
    if sort_by == 'rating':
        doctors = doctors.order_by('-avg_rating')
    elif sort_by == 'experience':
        doctors = doctors.order_by('-yearOfExperience')
    else:
        doctors = doctors.order_by('-avg_rating')
    
    data = {
        "doctors": doctors,
        "search_query": search_query,
        "subcategories": tblSubcategory.objects.all(),
        "cities": tblCity.objects.all(),
        "selected_subcategory": subcategory_id,
        "selected_city": city_id,
        "selected_experience": experience_filter,
        "selected_rating": rating_filter,
        "selected_mode": mode_filter,
        "selected_sort": sort_by,
    }
    return render(request, 'patient_search_doctors.html', data)
    
def patientAppointments(request):
    if 'user_id' not in request.session:
        return redirect('Login')
    
    if request.POST.get('btnBook'):
        user_id=request.session['user_id']
        c=tblClient.objects.filter(userID=user_id).first()
        doctor_id = request.POST.get('doctor')
        date = request.POST.get('app_date')
        time = request.POST.get('time_slot')

        time_slot=dt.strptime(time, '%I:%M').time()
        p=tblAppointment(None,c.clientID,doctor_id,date,time_slot,False,False)
        p.save()
        
        # Notify the doctor about the new appointment request
        doctor = tblDoctor.objects.filter(doctorID=doctor_id).first()
        if doctor:
            app_date = dt.strptime(date, '%Y-%m-%d').strftime("%b %d, %Y")
            app_time = time_slot.strftime("%I:%M %p")
            message = f"New appointment request from {c.name} for {app_date} at {app_time}."
            tblnotification.objects.create(
                userID=doctor.userID,
                message=message,
                isRead=False
            )
            
        return redirect('patientMyAppointments')
    data={
        "doctor":tblDoctor.objects.all()
    }        
    return render(request,'patient_book_appointment.html',data)


def doctorReviews(request):
    if 'doctorID' not in request.session:
        return redirect('Login')
    
    doctor_id = request.session['doctorID']
    doctor = tblDoctor.objects.filter(doctorID=doctor_id).first()
    reviews = tblReview.objects.filter(doctorID=doctor).order_by('-createdDT')
    
    avg_rating_dict = reviews.aggregate(Avg('rating'))
    avg_rating = avg_rating_dict['rating__avg'] or 0.0
    star5 = reviews.filter(rating=5).count()
    star4 = reviews.filter(rating=4).count()
    star3 = reviews.filter(rating=3).count()
    star2 = reviews.filter(rating=2).count()
    star1 = reviews.filter(rating=1).count()

    if reviews.count() > 0:
        p5 = (star5 / reviews.count()) * 100
        p4 = (star4 / reviews.count()) * 100
        p3 = (star3 / reviews.count()) * 100
        p2 = (star2 / reviews.count()) * 100
        p1 = (star1 / reviews.count()) * 100
    else:
        p5 = p4 = p3 = p2 = p1 = 0

    data = {
        "doctor": doctor,
        "reviews": reviews,
        "review_count": reviews.count(),
        "avg_rating": round(avg_rating, 1),
        'p5': p5,
        'p4': p4,
        'p3': p3,
        'p2': p2,
        'p1': p1,
    }
    return render(request, 'doctor_reviews.html', data)

def doctorMessages(request):
    if 'doctorID' not in request.session:
        return redirect('Login')
    
    doctor_id = request.session['doctorID']
    user_id = request.session['user_id']
    
    search_query = request.GET.get('search', '').strip()
    
    # Get all unique partners (patients) the doctor has chatted with
    # Logic: Get unique IDs of users who sent messages to this doctor or received messages from them
    chats = tblchat.objects.filter(
        models.Q(senderID=user_id) | models.Q(receiverID=user_id)
    ).order_by('-createdDT')
    
    partner_ids = []
    for chat in chats:
        other_id = chat.senderID if chat.senderID != user_id else chat.receiverID
        if other_id not in partner_ids:
            partner_ids.append(other_id)
    
    # Fetch user objects for these partners
    partners_list = []
    for pid in partner_ids:
        # Build query for the partner
        user_query = models.Q(userID=pid)
        if search_query:
            user_query &= (
                models.Q(userName__icontains=search_query) |
                models.Q(email__icontains=search_query)
            )
            
        p_user = tblUser.objects.filter(user_query).first()
        
        # If user doesn't match name/email, check if message content matches
        if not p_user and search_query:
            has_matching_message = chats.filter(
                (models.Q(senderID=pid, receiverID=user_id) | models.Q(senderID=user_id, receiverID=pid)) &
                models.Q(message__icontains=search_query)
            ).exists()
            
            if has_matching_message:
                p_user = tblUser.objects.filter(userID=pid).first()
                
        if p_user:
            # Get last message for this partner
            last_msg = chats.filter(
                models.Q(senderID=pid, receiverID=user_id) | 
                models.Q(senderID=user_id, receiverID=pid)
            ).first()
            
            partners_list.append({
                'user': p_user,
                'last_message': last_msg,
                'unread_count': chats.filter(senderID=pid, receiverID=user_id, isRead=False).count()
            })
    
    data = {
        "doctor": tblDoctor.objects.filter(doctorID=doctor_id).first(),
        "partners": partners_list,
        "search_query": search_query,
    }        
    return render(request, 'doctor_messages.html', data)
    
def doctorManageBlogs(request):
    if 'doctorID' not in request.session:
        return redirect('Login')
    
    doctor_id = request.session['doctorID']
    doctor = tblDoctor.objects.filter(doctorID=doctor_id).first()
    
    if request.method == 'POST':
        # Handle Delete
        delete_id = request.POST.get('delete_blog_id')
        if delete_id:
            blog = tblDoctorPost.objects.filter(doctorPostID=delete_id, doctorID=doctor).first()
            if blog:
                blog.delete()
            return redirect('doctorManageBlogs')
            
        # Handle Edit
        blog_id = request.POST.get('blog_id')
        if blog_id:
            blog = tblDoctorPost.objects.filter(doctorPostID=blog_id, doctorID=doctor).first()
            if blog:
                blog.title = request.POST.get('title')
                blog.description = request.POST.get('content')
                new_image = request.FILES.get('image')
                if new_image:
                    blog.thumbnail = new_image
                blog.save()
            return redirect('doctorManageBlogs')
            
    blogs = tblDoctorPost.objects.filter(doctorID=doctor).order_by('-createDT')
    
    data = {
        "doctor": doctor,
        "blogs": blogs,
    }
    return render(request, 'doctor_manage_blogs.html', data)

def patientMyAppointments(request):
    if 'clientID' not in request.session:
        return redirect('Login')
    
    client_id = request.session['clientID']
    appointments = tblAppointment.objects.filter(clientID=client_id)
    
    # Count calculations for summary cards (before filtering)
    total_count = appointments.count()
    upcoming_count = appointments.filter(isAccepted=False, isRejected=False).count()
    completed_count = appointments.filter(isAccepted=True).count()
    cancelled_count = appointments.filter(isRejected=True).count()
    
    # --- FILTERS ---
    search = request.GET.get('search', '').strip()
    filter_date = request.GET.get('date', '').strip()
    filter_doctor = request.GET.get('doctor', '').strip()
    filter_status = request.GET.get('status', '').strip()
    
    # Search filter — doctor name or appointment ID
    if search:
        appointments = appointments.filter(
            models.Q(doctorID__displayName__icontains=search) |
            models.Q(appointmentID__icontains=search)
        )
    
    # Date filter
    if filter_date:
        appointments = appointments.filter(appointmentDate=filter_date)
    
    # Doctor filter
    if filter_doctor:
        appointments = appointments.filter(doctorID=filter_doctor)
    
    # Status filter
    if filter_status == 'Upcoming':
        appointments = appointments.filter(isAccepted=False, isRejected=False)
    elif filter_status == 'Completed':
        appointments = appointments.filter(isAccepted=True)
    elif filter_status == 'Cancelled':
        appointments = appointments.filter(isRejected=True)
    
    appointments = appointments.order_by('-appointmentDate', '-appointmentTime')
    
    # Build doctor list for the dropdown (unique doctors this patient has appointments with)
    all_patient_appointments = tblAppointment.objects.filter(clientID=client_id)
    doctor_ids = all_patient_appointments.values_list('doctorID', flat=True).distinct()
    doctor_list = tblDoctor.objects.filter(doctorID__in=doctor_ids)
    
    data = {
        "appointments": appointments,
        "total_count": total_count,
        "upcoming_count": upcoming_count,
        "completed_count": completed_count,
        "cancelled_count": cancelled_count,
        "doctor_list": doctor_list,
    }
    
    return render(request, 'patient_my_appointments.html', data)

def patientMedicalHistory(request):
    data={
        "appointments":tblAppointment.objects.filter(clientID=request.session['clientID']).all()
    }
    return render(request, 'patient_medical_history.html',data)
def patientProfileUpdate(request):
    if 'user_id' not in request.session:
        return redirect('Login')
    user_id=request.session['user_id']
    c=tblClient.objects.filter(userID=user_id).first()
    cities=tblCity.objects.all()
    states=tblState.objects.all()
    city_id = request.GET.get('city')

    
    data={
        "user":tblUser.objects.filter(userID=user_id).first(),
        "client":c,
        "cities":cities,
        "states":states
    }
    return render(request, 'patient_update_profile.html',data)

def patientMessages(request):
    if 'user_id' not in request.session:
        return redirect('Login')
    user_id = request.session['user_id']
    
    notifications = tblnotification.objects.filter(userID=user_id).order_by('-createdDT')
    unread_count = notifications.filter(isRead=False).count()
    
    # Get all unique partners (doctors) the patient has chatted with
    chats = tblchat.objects.filter(
        models.Q(senderID=user_id) | models.Q(receiverID=user_id)
    ).order_by('-createdDT')
    
    partner_ids = []
    for chat in chats:
        other_id = chat.senderID if chat.senderID != user_id else chat.receiverID
        if other_id not in partner_ids:
            partner_ids.append(other_id)
    
    # Fetch user objects for these partners
    partners_list = []
    for pid in partner_ids:
        p_user = tblUser.objects.filter(userID=pid).first()
        if p_user:
            # Get last message for this partner
            last_msg = chats.filter(
                models.Q(senderID=pid, receiverID=user_id) | 
                models.Q(senderID=user_id, receiverID=pid)
            ).first()
            
            partners_list.append({
                'user': p_user,
                'last_message': last_msg,
                'unread_count': chats.filter(senderID=pid, receiverID=user_id, isRead=False).count()
            })
    
    data = {
        "user": tblUser.objects.filter(userID=user_id).first(),
        "notifications": notifications,
        "unread_count": unread_count,
        "partners": partners_list,
    }
    return render(request, 'patient_messages_notifications.html', data)
    
def send_message(request):
    if request.method == 'POST':
        if 'user_id' not in request.session:
            return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)
            
        sender_id = request.session['user_id']
        receiver_id = request.POST.get('receiver_id')
        message_text = request.POST.get('message')
        
        if not receiver_id or not message_text:
            return JsonResponse({'status': 'error', 'message': 'Missing data'}, status=400)
            
        # Save chat message
        tblchat.objects.create(
            senderID=sender_id,
            receiverID=receiver_id,
            message=message_text,
            isRead=False
        )
        
        # Create notification for receiver
        sender_user = tblUser.objects.filter(userID=sender_id).first()
        receiver_user = tblUser.objects.filter(userID=receiver_id).first()
        
        if receiver_user and sender_user:
            notif_message = f"New message from {sender_user.userName}: '{message_text[:30]}...'"
            tblnotification.objects.create(
                userID=receiver_user,
                message=notif_message,
                isRead=False
            )
            
        return JsonResponse({'status': 'success'})
        
    return HttpResponseBadRequest("Invalid request method")

def patientPostDetails(request,id):
    data={
        "blogs":tblDoctorPost.objects.filter(doctorPostID=id),
        'comments':tblComments.objects.filter(doctorPostID=id, parent=None).order_by('-createdDT')
    }
    if request.POST.get('btnComment'):
        comment=request.POST.get('comment')
        parent_id=request.POST.get('parent_id')
        user_id=request.session['user_id']
        post=tblDoctorPost.objects.filter(doctorPostID=id).first()
        user=tblUser.objects.filter(userID=user_id).first()
        if user_id:
            parent_obj=None
            if parent_id:
                parent_obj=tblComments.objects.filter(commentsID=parent_id).first()
            new_comment=tblComments(
                comment=comment,
                userID=user,
                doctorPostID=post,
                parent=parent_obj
            )
            new_comment.save()
            return redirect('patientPostDetails', id=id)
    return render(request, 'patient_post_details.html',data)

def get_unread_notifications(request):
    if 'user_id' not in request.session:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)
    
    user_id = request.session['user_id']
    user = tblUser.objects.filter(userID=user_id).first()
    
    if not user:
        return JsonResponse({'status': 'error', 'message': 'User not found'}, status=404)
        
    notifications = tblnotification.objects.filter(userID=user, isRead=False).order_by('-createdDT')
    
    notif_list = []
    for notif in notifications:
        notif_list.append({
            'id': notif.notificationID,
            'message': notif.message,
            'time': notif.createdDT.strftime("%b %d, %Y %I:%M %p")
        })
        
    return JsonResponse({
        'status': 'success',
        'count': notifications.count(),
        'notifications': notif_list
    })

def get_chat_history(request):
    if 'user_id' not in request.session:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)
    
    user_id = request.session['user_id']
    partner_id = request.GET.get('partner_id')
    
    if not partner_id:
        return JsonResponse({'status': 'error', 'message': 'Missing partner ID'}, status=400)
    
    partner = tblUser.objects.filter(userID=partner_id).first()
    if not partner:
        return JsonResponse({'status': 'error', 'message': 'Partner not found'}, status=404)
    
    # Fetch all chats between user and partner
    chats = tblchat.objects.filter(
        (models.Q(senderID=user_id) & models.Q(receiverID=partner_id)) |
        (models.Q(senderID=partner_id) & models.Q(receiverID=user_id))
    ).order_by('createdDT')
    
    # Mark messages as read if receiver is current user
    chats.filter(receiverID=user_id, isRead=False).update(isRead=True)
    
    messages = []
    for chat in chats:
        messages.append({
            'sender_id': str(chat.senderID),
            'message': chat.message,
            'time': chat.createdDT.strftime("%b %d, %Y %I:%M %p"),
            'is_sent': str(chat.senderID) == str(user_id)
        })
    
    return JsonResponse({
        'status': 'success',
        'partner': {
            'id': partner_id,
            'name': partner.userName,
            'profile_pic': partner.profilePic.url if partner.profilePic else 'https://ui-avatars.com/api/?name=' + partner.userName,
        },
        'messages': messages,
        'current_user_id': user_id
    })

def mark_notifications_read(request):
    if request.method == 'POST':
        if 'user_id' not in request.session:
            return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)
            
        user_id = request.session['user_id']
        user = tblUser.objects.filter(userID=user_id).first()
        
        notif_id = request.POST.get('notification_id')
        
        if notif_id:
            # Mark specific notification
            tblnotification.objects.filter(notificationID=notif_id, userID=user).update(isRead=True)
        else:
            # Mark all as read
            tblnotification.objects.filter(userID=user, isRead=False).update(isRead=True)
            
        return JsonResponse({'status': 'success'})
        
    return HttpResponseBadRequest("Invalid request method")