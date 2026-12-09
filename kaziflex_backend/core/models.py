from django.db import models
from django.templatetags.static import static


class Category(models.Model):
    """A kind of casual work (Cleaning, Plumbing...). Used by jobs and by workers' skills."""

    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(unique=True)
    icon = models.CharField(max_length=40, default="bi-briefcase", help_text="A Bootstrap Icons class, e.g. bi-droplet")
    image = models.ImageField(upload_to="categories/", blank=True, help_text="Photo of this kind of work")
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    @property
    def image_url(self):
        """Uploaded photo if there is one, otherwise static/img/categories/<slug>.jpg."""
        if self.image:
            return self.image.url
        return static(f"img/categories/{self.slug}.jpg")


class Testimonial(models.Model):
    """Shown on the landing page. Only add real feedback from real users."""

    name = models.CharField(max_length=80)
    description = models.CharField(max_length=120, help_text='e.g. "Cleaner, Mombasa" or "Hardware shop owner, Nakuru"')
    quote = models.TextField()
    photo = models.ImageField(upload_to="testimonials/", blank=True)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} - {self.description}"
