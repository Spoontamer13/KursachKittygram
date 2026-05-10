from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Cat(models.Model):
    class Gender(models.TextChoices):
        MALE = "male", "Кот"
        FEMALE = "female", "Кошка"
        UNKNOWN = "unknown", "Неизвестно"

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cats")
    breed = models.CharField(max_length=120, blank=True)
    color = models.CharField(max_length=80, blank=True)
    gender = models.CharField(max_length=20, choices=Gender.choices, default=Gender.UNKNOWN)
    birth_date = models.DateField(blank=True, null=True)
    bio = models.TextField(blank=True)
    photo = models.ImageField(upload_to="cats/", blank=True, null=True)
    is_public = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name",)
        indexes = [
            models.Index(fields=("owner", "is_public")),
            models.Index(fields=("gender", "birth_date")),
        ]
        verbose_name = "Кот"
        verbose_name_plural = "Коты"

    def __str__(self):
        return self.name


class CatRelation(models.Model):
    class RelationType(models.TextChoices):
        MOTHER = "mother", "Мать"
        FATHER = "father", "Отец"
        PARENT = "parent", "Родитель"

    parent = models.ForeignKey(Cat, on_delete=models.CASCADE, related_name="children_links")
    child = models.ForeignKey(Cat, on_delete=models.CASCADE, related_name="parent_links")
    relation_type = models.CharField(max_length=20, choices=RelationType.choices, default=RelationType.PARENT)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="created_cat_relations")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("parent", "child"), name="unique_cat_parent_child"),
        ]
        ordering = ("child__name", "parent__name")
        verbose_name = "Родственная связь"
        verbose_name_plural = "Родственные связи"

    def __str__(self):
        return f"{self.parent} -> {self.child}"

    def clean(self):
        if self.parent_id and self.child_id and self.parent_id == self.child_id:
            raise ValidationError("Кот не может быть родителем самого себя.")
        if self.parent_id and self.child_id and self._creates_cycle():
            raise ValidationError("Связь создает цикл в семейном древе.")

    def _creates_cycle(self):
        if not self.parent_id or not self.child_id:
            return False
        target = self.parent_id
        stack = [self.child_id]
        seen = set()
        while stack:
            current = stack.pop()
            if current == target:
                return True
            if current in seen:
                continue
            seen.add(current)
            stack.extend(CatRelation.objects.filter(parent_id=current).values_list("child_id", flat=True))
        return False
