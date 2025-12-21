from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from core.models import Group, Promise, Relationship, Profile
from django.utils import timezone
from datetime import timedelta
import random

User = get_user_model()

class Command(BaseCommand):
    help = 'Seeds the database with Marvel characters for the Official Demo (Excluding Antman)'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.WARNING('Seeding Data...'))

        # 1. Create Users
        # Antman is EXCLUDED (Manual Sign Up)
        users = {
            'spiderman': {'email': 'peter@avengers.com', 'first_name': 'Peter', 'last_name': 'Parker'},
            'deadpool': {'email': 'wade@avengers.com', 'first_name': 'Wade', 'last_name': 'Wilson'},
            'hawkeye': {'email': 'clint@avengers.com', 'first_name': 'Clint', 'last_name': 'Barton'},
        }

        created_users = {}
        for username, data in users.items():
            user, created = User.objects.get_or_create(
                username=username,
                email=data['email'],
                defaults={
                    'first_name': data['first_name'],
                    'last_name': data['last_name']
                }
            )
            if created:
                user.set_password('Avengers@2025!')
                user.save()
                self.stdout.write(f"Created User: {username}")
            else:
                self.stdout.write(f"User exists: {username}")
            
            created_users[username] = user

        # 2. Setup Profiles (Trust Scores)
        # Spiderman: High Reliability
        self._update_profile(created_users['spiderman'], reliability=950.0, empathy=80.0)
        
        # Deadpool: Low Reliability
        self._update_profile(created_users['deadpool'], reliability=200.0, empathy=10.0)

        # Hawkeye: Neutral
        self._update_profile(created_users['hawkeye'], reliability=500.0, empathy=50.0)
        
        # 3. Create Groups
        # Infinity War: Spiderman, Hawkeye
        infinity_war, _ = Group.objects.get_or_create(
            name="Infinity War",
            defaults={'created_by': created_users['spiderman']}
        )
        infinity_war.members.add(created_users['spiderman'], created_users['hawkeye'])
        self.stdout.write("Created Group: Infinity War")

        # Endgame: Spiderman, Hawkeye, Deadpool (Antman will join later)
        endgame, _ = Group.objects.get_or_create(
            name="Endgame",
            defaults={'created_by': created_users['spiderman']}
        )
        endgame.members.add(created_users['spiderman'], created_users['hawkeye'], created_users['deadpool'])
        self.stdout.write("Created Group: Endgame")

        self.stdout.write(self.style.SUCCESS('Successfully seeded demo data!'))

    def _update_profile(self, user, reliability, empathy):
        profile, _ = Profile.objects.get_or_create(user=user)
        profile.reliability_rating = reliability
        profile.empathy_score = empathy
        profile.save()
