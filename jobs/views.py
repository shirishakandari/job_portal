import unicodedata
import json
import re
from django.utils.safestring import mark_safe
from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q
from django.utils.html import linebreaks
from django.contrib import messages
from .models import Job
from userauth.views import otp_required

def home(request):
    jobs = Job.objects.filter(
        is_active=True,
        closing_date__gte=timezone.localdate()
    ).order_by('-created_at')[:3]

    return render(request, 'jobs/home.html', {
        'jobs': jobs
    })

def job_list(request):
    jobs_list = Job.objects.filter(
        is_active=True,
        closing_date__gte=timezone.localdate()
    ).order_by('-created_at')

    search_query = request.GET.get('q', '').strip()
    location = request.GET.get('location', '').strip()
    job_type = request.GET.get('job_type', '').strip()
    department = request.GET.get('department', '').strip()

    if search_query:
        jobs_list = jobs_list.filter(
            Q(title__icontains=search_query) |
            Q(department__icontains=search_query) |
            Q(location__icontains=search_query)
        )

    if location:
        jobs_list = jobs_list.filter(
            location__icontains=location
        )

    if job_type:
        jobs_list = jobs_list.filter(job_type=job_type)

    if department:
        jobs_list = jobs_list.filter(
            department__icontains=department
        )

    paginator = Paginator(jobs_list, 6)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'jobs': page_obj,
        'page_obj': page_obj,
        'search_query': search_query,
        'selected_location': location,
        'selected_job_type': job_type,
        'selected_department': department,
    }

    return render(request, 'jobs/job_list.html', context)

def build_job_schema(request, job):

    job_url = request.build_absolute_uri(
        f"/jobs/{job.slug}/"
    )

    schema = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": job.title,
        "description": str(linebreaks(job.description)),

        "identifier": {
            "@type": "PropertyValue",
            "name": "Job Portal",
            "value": str(job.pk),
        },

        "datePosted": job.created_at.date().isoformat(),
        "validThrough": job.closing_date.isoformat(),
        "employmentType": {
    "Full Time": "FULL_TIME",
    "Part Time": "PART_TIME",
    "Internship": "INTERN",
    "Contract": "CONTRACTOR",
}.get(job.job_type, "OTHER"),
        "url": job_url,
        "directApply": True,

        "hiringOrganization": {
            "@type": "Organization",
            "name": "Avalanche High-Tech Enterprises",
            "sameAs": "https://avalanchehigh-techenterprises.com/",
            "logo": request.build_absolute_uri(
        "/static/img/company-logo.jpeg"
    ),
        },
    }

    # Handle remote and non-remote jobs
    if job.location.strip().lower() == "remote":
        schema["jobLocationType"] = "TELECOMMUTE"
        schema["applicantLocationRequirements"] = {
            "@type": "Country",
            "name": "India",
        }
    else:
        schema["jobLocation"] = {
            "@type": "Place",
            "address": {
                "@type": "PostalAddress",
                "addressLocality": job.location,
            },
        }

    # Add salary only when a valid salary range is available
    if job.salary_range:
        try:
            salary_values = job.salary_range.replace(",", "").split("_")

            if len(salary_values) == 2:
                min_salary = float(salary_values[0])
                max_salary = float(salary_values[1])

                if min_salary <= max_salary:
                    schema["baseSalary"] = {
                        "@type": "MonetaryAmount",
                        "currency": "INR",
                        "value": {
                            "@type": "QuantitativeValue",
                            "minValue": min_salary,
                            "maxValue": max_salary,
                            "unitText": "YEAR",
                        },
                    }

        except (ValueError, TypeError):
            pass

    return schema
     
def job_detail(request, slug):
    job = get_object_or_404(
        Job,
        slug=slug,
        is_active=True,
        closing_date__gte=timezone.localdate()
    )

    can_apply = (
        job.is_active and
        job.closing_date >= timezone.localdate()
    )

    job_schema = build_job_schema(request, job)
    job_schema_json = mark_safe(
        json.dumps(job_schema).replace("<", "\\u003c")
    )

    return render(request, 'jobs/job_detail.html', {
        'job': job,
        'can_apply': can_apply,
        'job_schema_json': job_schema_json,
    })


def contact(request):
    return render(request, 'jobs/contact.html')

def clean_pasted_text(text):
    text = unicodedata.normalize("NFC", text)

    cleaned_text = "".join(
        char for char in text
        if char in "\n\t" or not unicodedata.category(char).startswith("C")
    )

    return cleaned_text.strip()

@otp_required
def create_job(request):

    if request.method == 'POST':
        attempts = request.session.get('job_post_attempts', [])
        now = timezone.now().timestamp()

        attempts = [t for t in attempts if now - t < 600]

        if len(attempts) >= 5:
            messages.error(request, "Too many attempts. Please try again after 10 minutes.")
            return render(request, 'jobs/create_job.html')

        attempts.append(now)
        request.session['job_post_attempts'] = attempts

        title = request.POST.get('title', '').strip()
        company = request.POST.get('company', '').strip()
        location = request.POST.get('location', '').strip()
        description = clean_pasted_text(
            request.POST.get('description', '')
        )
    
        if not title or not company or not location or not description:
            messages.error(request, "All fields are required.")
            return render(request, 'jobs/create_job.html')
            
        if Job.objects.filter(title__iexact=title).exists():
            messages.error(request, "A job with this title already exists.")
            return render(request, 'jobs/create_job.html')

        if len(description) > 5000:
            messages.error(request, "Job description cannot exceed 5000 characters.")
            return render(request, 'jobs/create_job.html')

        if '<' in description or '>' in description:
            messages.error(request, "HTML tags are not allowed in the job description.")
            return render(request, 'jobs/create_job.html')
        
        link_pattern = r'(https?://\S+|www\.\S+|\b[\w-]+\.(com|in|org|net|edu|gov)\b)'

        if re.search(link_pattern, description, re.IGNORECASE):
            messages.error(request, "Links are not allowed in the job description.")
            return render(request, 'jobs/create_job.html')

        department = "General"
        job_type = "Full Time"
        experience_level = "Fresher"
        requirements = "Please refer to the job description."
        responsibilities = "Please refer to the job description."
        closing_date = timezone.localdate() + timezone.timedelta(days=30)

        Job.objects.create(
            title=title,
            company=company,
            employer_email=request.session.get('email', ''),
            department=department,
            location=location,
            job_type=job_type,
            experience_level=experience_level,
            salary_range="",
            description=description,
            requirements=requirements,
            responsibilities=responsibilities,
            closing_date=closing_date,
            is_active=True,
        )

        messages.success(request, "Job posting created successfully!")
        return redirect('job_list')

    return render(request, 'jobs/create_job.html')