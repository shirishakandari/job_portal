from django.contrib.sitemaps import Sitemap
from django.utils import timezone
from django.urls import reverse
from .models import Job

class JobSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Job.objects.filter(
            is_active=True,
            closing_date__gte=timezone.localdate()
        )

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return reverse(
            'job_detail',
            kwargs={'slug': obj.slug}
        )
class StaticViewSitemap(Sitemap):
    priority = 0.5
    changefreq = "monthly"

    def items(self):
        return ['home', 'job_list', 'contact']

    def location(self, item):
        return reverse(item)
