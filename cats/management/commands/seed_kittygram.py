from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from cats.models import Cat, CatRelation


class Command(BaseCommand):
    help = "Создает демонстрационные данные Kittygram: пользователей, котов и семейное древо."

    def handle(self, *args, **options):
        User = get_user_model()
        admin, _ = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@example.com", "role": User.Role.ADMIN, "is_staff": True, "is_superuser": True},
        )
        admin.set_password("admin12345")
        admin.save()

        user, _ = User.objects.get_or_create(username="catlover", defaults={"email": "catlover@example.com"})
        user.set_password("catlover12345")
        user.save()

        breeder, _ = User.objects.get_or_create(
            username="breeder",
            defaults={"email": "breeder@example.com", "role": User.Role.ORGANIZER},
        )
        breeder.set_password("breeder12345")
        breeder.save()

        cats = {
            "marta": {
                "name": "Марта",
                "owner": breeder,
                "breed": "Мейн-кун",
                "color": "серебристый",
                "gender": Cat.Gender.FEMALE,
                "birth_date": date(2018, 4, 12),
                "bio": "Спокойная кошка, основательница семейной линии.",
            },
            "bars": {
                "name": "Барс",
                "owner": breeder,
                "breed": "Мейн-кун",
                "color": "дымчатый",
                "gender": Cat.Gender.MALE,
                "birth_date": date(2017, 9, 3),
                "bio": "Крупный кот с отличной родословной.",
            },
            "luna": {
                "name": "Луна",
                "owner": user,
                "breed": "Мейн-кун",
                "color": "серебристый табби",
                "gender": Cat.Gender.FEMALE,
                "birth_date": date(2021, 6, 20),
                "bio": "Дочь Марты и Барса, активная участница Kittygram.",
            },
            "simba": {
                "name": "Симба",
                "owner": user,
                "breed": "Мейн-кун",
                "color": "рыжий",
                "gender": Cat.Gender.MALE,
                "birth_date": date(2022, 2, 14),
                "bio": "Потомок Луны, любит внимание и фотографии.",
            },
        }
        created = {}
        for slug, data in cats.items():
            created[slug], _ = Cat.objects.get_or_create(slug=slug, defaults=data)

        relations = [
            (created["marta"], created["luna"], CatRelation.RelationType.MOTHER),
            (created["bars"], created["luna"], CatRelation.RelationType.FATHER),
            (created["luna"], created["simba"], CatRelation.RelationType.MOTHER),
        ]
        for parent, child, relation_type in relations:
            CatRelation.objects.get_or_create(
                parent=parent,
                child=child,
                defaults={"relation_type": relation_type, "created_by": breeder},
            )
        self.stdout.write(self.style.SUCCESS("Kittygram demo data created."))
