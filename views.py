from django.shortcuts import render, redirect

# Contoh kredensial demo FYP (gantikan dengan authenticate() / DB sebenar anda)
DEMO_USERS = {
    '20DIT24F2011': {'password': 'password123', 'role': 'student'},
    'COM001': {'password': 'password123', 'role': 'committee'},
    'ADV001': {'password': 'password123', 'role': 'advisor'},
    'ADM001': {'password': 'password123', 'role': 'admin'},
}

def home_redirect(request):
    role = request.session.get('campusact_role')
    if not request.session.get('campusact_user'):
        return redirect('login')
    if role == 'committee':
        return redirect('organizer')
    if role in ('advisor', 'admin'):
        return redirect('admin_dashboard')
    return redirect('student')

def login_view(request):
    context = {'selected_role': 'student', 'matric_no': ''}

    if request.method == 'POST':
        role = request.POST.get('role', 'student').strip()
        matric_no = request.POST.get('matric_no', '').strip()
        password = request.POST.get('password', '').strip()

        context['selected_role'] = role
        context['matric_no'] = matric_no

        if not matric_no or not password:
            context['error'] = 'Invalid password'
            return render(request, 'login.html', context)

        user = DEMO_USERS.get(matric_no)
        if not user or user['password'] != password:
            context['error'] = 'Invalid password'
            return render(request, 'login.html', context)

        request.session['campusact_user'] = matric_no
        request.session['campusact_role'] = role

        if role == 'committee':
            return redirect('organizer')
        if role in ('advisor', 'admin'):
            return redirect('admin_dashboard')
        return redirect('student')

    return render(request, 'login.html', context)

def student_view(request):
    return render(request, 'student.html', {
        'user_id': request.session.get('campusact_user', '20DIT24F2011'),
    })

def organizer_view(request):
    return render(request, 'organizer.html')

def new_programme_view(request):
    return render(request, 'new_programme.html')

def programme_view(request):
    return render(request, 'programme.html')

def admin_dashboard_view(request):
    return render(request, 'admin.html')