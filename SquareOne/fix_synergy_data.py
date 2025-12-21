"""
Synergy Data Fix Script
A standalone maintenance script used to correct or backfill synergy data for groups/users explicitly.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SquareOne.settings')
django.setup()

from core.models import Relationship

def run():
    print("Checking relationships...")
    count = Relationship.objects.filter(synergy_score=0).update(synergy_score=50.0)
    print(f"Updated {count} relationships.")

if __name__ == '__main__':
    run()
