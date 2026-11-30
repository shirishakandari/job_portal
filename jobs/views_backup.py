import json
from django.utils.safestring import mark_safe
from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q
from .models import Job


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
        jobs_list = jobs_list.filter(
            job_type=job_type
        )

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
        "description": job.description,
        "identifier": {
            "@type": "PropertyValue",
            "name": "Job Portal",
            "value": str(job.pk),
        },
        "datePosted": job.created_at.date().isoformat(),
        "validThrough": job.closing_date.isoformat(),
        "employmentType": job.job_type.upper().replace(" ", "_"),
        "url": job_url,
        "directApply": True,
    }

    return schema

    })


