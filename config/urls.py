
"""
URL configuration for config project.
"""

from django.contrib import admin
from django.urls import path, include
from django.contrib.sitemaps.views import sitemap
from jobs.sitemaps import JobSitemap, StaticViewSitemap

urlpatterns = [
    # HR Admin Panel
    path('company-hr-panel/', admin.site.urls),

    # Home page, job listing and job details
    path('', include('jobs.urls')),

    # User authentication URLs
     path('auth/', include('userauth.urls')),


    # Job application URLs
    path('applications/', include('applications.urls')),

    # XML Sitemap
    path(
        'sitemap.xml',
        sitemap,   
    {'sitemaps': {
    'jobs': JobSitemap,
    'static': StaticViewSitemap,  
}},
 name='django.contrib.sitemaps.views.sitemap'
),
]
