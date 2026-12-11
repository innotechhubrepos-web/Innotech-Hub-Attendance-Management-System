"""Seed database with initial data."""
import asyncio
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.models.user import User, UserRole
from app.core.security import hash_password

async def seed():
    async with AsyncSessionLocal() as db:
        # Check if admin exists
        result = await db.execute(select(User).where(User.email == "admin@innotech.com"))
        if result.scalar_one_or_none():
            print("❌ Admin already exists. Skipping seed.")
            return
        
        # Create admin
        admin = User(
            email="admin@innotech.com",
            password_hash=hash_password("admin123"),
            full_name="Admin User",
            role=UserRole.ADMIN
        )
        db.add(admin)
        
        # Create test member
        member = User(
            email="member@innotech.com",
            password_hash=hash_password("member123"),
            full_name="Test Member",
            role=UserRole.MEMBER
        )
        db.add(member)
        
        # Create another test member
        member2 = User(
            email="student@innotech.com",
            password_hash=hash_password("student123"),
            full_name="John Doe",
            role=UserRole.MEMBER
        )
        db.add(member2)
        
        await db.commit()
        print("✅ Seed data created successfully!")
        print("\n📋 Login Credentials:")
        print("   Admin: admin@innotech.com / admin123")
        print("   Member 1: member@innotech.com / member123")
        print("   Member 2: student@innotech.com / student123")

if __name__ == "__main__":
    asyncio.run(seed())
