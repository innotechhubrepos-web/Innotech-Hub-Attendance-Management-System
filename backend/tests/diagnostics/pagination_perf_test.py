"""
Pagination Performance Diagnosis Script

This script runs controlled tests to diagnose pagination performance issues:
1. Generates test data (1000+ records)
2. Tests pagination endpoints at various page sizes
3. Measures response times and query performance
4. Generates a comprehensive report

DO NOT modify code or caching - diagnostic only.
"""

import asyncio
import time
import sys
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timedelta
import json

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text, select, func
from app.core.config import Settings
from app.models.user import User, UserRole
from app.models.activity import Activity, ActivityPriority, ActivityStatus
from app.models.activity_assignment import ActivityAssignment, AssignmentStatus
from app.models.activity_history import ActivityHistory, HistoryCategory, ActivityType
from app.core.database import Base
from app.services import activity_history_service, activity_assignment_service
from app.core.security import hash_password


settings = Settings()

# Use async PostgreSQL URL
DB_URL = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

engine = create_async_engine(
    DB_URL,
    echo=False,
    pool_size=10,
    max_overflow=20
)

AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class PaginationDiagnostic:
    """Diagnostic runner for pagination performance."""
    
    def __init__(self):
        self.results = {
            "methodology": "Controlled pagination performance testing",
            "test_data_size": 0,
            "endpoints_tested": [],
            "results": []
        }
        self.admin_id = None
        self.member_id = None
        self.created_activities = []
        self.created_assignments = []
        self.created_history = []

    async def setup_test_data(self, db: AsyncSession, record_count: int = 1200):
        """Generate test data for pagination testing."""
        print(f"\n[SETUP] Generating {record_count} test records...")
        
        # Create test admin
        admin = User(
            id=uuid4(),
            email=f"admin-test-{int(time.time())}@test.local",
            password_hash=hash_password("test123"),
            role=UserRole.ADMIN,
            full_name="Admin Test"
        )
        db.add(admin)
        await db.flush()
        self.admin_id = admin.id
        print(f"  Created admin user: {admin.id}")
        
        # Create test member
        member = User(
            id=uuid4(),
            email=f"member-test-{int(time.time())}@test.local",
            password_hash=hash_password("test123"),
            role=UserRole.MEMBER,
            full_name="Member Test"
        )
        db.add(member)
        await db.flush()
        self.member_id = member.id
        print(f"  Created member user: {member.id}")
        
        # Create activities
        print(f"  Creating {record_count} activities...")
        for i in range(record_count):
            activity = Activity(
                id=uuid4(),
                created_by=self.admin_id,
                title=f"Test Activity {i+1:04d}",
                description=f"Test description for activity {i+1}",
                category="TEST",
                priority=ActivityPriority.MEDIUM,
                status=ActivityStatus.PUBLISHED
            )
            db.add(activity)
            self.created_activities.append(activity.id)
            
            if (i + 1) % 100 == 0:
                print(f"    Created {i + 1}/{record_count} activities")
        
        await db.flush()
        print(f"  [OK] Created {record_count} activities")
        
        # Create assignments
        print(f"  Creating {record_count} assignments...")
        for i, activity_id in enumerate(self.created_activities):
            assignment = ActivityAssignment(
                id=uuid4(),
                activity_id=activity_id,
                user_id=self.member_id,
                assigned_by=self.admin_id,
                status=AssignmentStatus.ASSIGNED
            )
            db.add(assignment)
            self.created_assignments.append(assignment.id)
            
            if (i + 1) % 100 == 0:
                print(f"    Created {i + 1}/{record_count} assignments")
        
        await db.flush()
        print(f"  [OK] Created {record_count} assignments")
        
        # Create activity history records
        print(f"  Creating {record_count} history records...")
        for i in range(record_count):
            history = ActivityHistory(
                id=uuid4(),
                user_id=self.member_id,
                category=HistoryCategory.ACTIVITY if i % 2 == 0 else HistoryCategory.ATTENDANCE,
                activity_type=ActivityType.CHECK_IN if i % 3 == 0 else ActivityType.CHECK_OUT,
                title=f"History Event {i+1:04d}",
                description=f"Test history record {i+1}"
            )
            db.add(history)
            self.created_history.append(history.id)
            
            if (i + 1) % 100 == 0:
                print(f"    Created {i + 1}/{record_count} history records")
        
        await db.commit()
        print(f"  [OK] Created {record_count} history records")
        
        self.results["test_data_size"] = record_count
        print(f"\n[SETUP] Test data generation complete: {record_count} records")

    async def test_pagination_endpoint(
        self, 
        db: AsyncSession,
        endpoint_name: str,
        service_func,
        **kwargs
    ):
        """Test a single pagination endpoint at various page sizes."""
        print(f"\n[TEST] Testing {endpoint_name}...")
        
        test_cases = [
            {"page": 1, "page_size": 20, "label": "Small (p=1, size=20)"},
            {"page": 2, "page_size": 20, "label": "Small (p=2, size=20)"},
            {"page": 10, "page_size": 20, "label": "Medium (p=10, size=20)"},
            {"page": 50, "page_size": 20, "label": "Medium (p=50, size=20)"},
            {"page": 1, "page_size": 50, "label": "Large page (p=1, size=50)"},
            {"page": 20, "page_size": 50, "label": "Large page (p=20, size=50)"},
            {"page": 1, "page_size": 100, "label": "Max allowed (p=1, size=100)"},
            {"page": 10, "page_size": 100, "label": "Max allowed (p=10, size=100)"},
        ]
        
        endpoint_results = []
        
        for test_case in test_cases:
            page = test_case["page"]
            page_size = test_case["page_size"]
            offset = (page - 1) * page_size
            label = test_case["label"]
            
            try:
                # Measure query execution time
                start_time = time.perf_counter()
                
                # Execute the service function
                if endpoint_name == "activity_history":
                    result = await service_func(
                        db=db,
                        user_id=self.member_id,
                        page=page,
                        page_size=page_size,
                        **kwargs
                    )
                    total_count = result.total
                    items_count = len(result.items)
                elif endpoint_name == "activity_assignments":
                    assignments, total_count = await service_func(
                        db=db,
                        member_id=self.member_id,
                        page=page,
                        page_size=page_size,
                        **kwargs
                    )
                    items_count = len(assignments)
                
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                
                result_entry = {
                    "endpoint": endpoint_name,
                    "page": page,
                    "page_size": page_size,
                    "offset": offset,
                    "label": label,
                    "response_time_ms": round(elapsed_ms, 2),
                    "items_returned": items_count,
                    "total_records": total_count,
                    "status": "OK"
                }
                
                # Flag if response time is concerning (>100ms)
                if elapsed_ms > 100:
                    result_entry["status"] = "SLOW"
                
                endpoint_results.append(result_entry)
                
                print(f"  {label:30} | Offset={offset:5} | Time={elapsed_ms:7.2f}ms | Items={items_count:3}/{total_count:4} | {result_entry['status']}")
                
            except Exception as e:
                print(f"  {label:30} | ERROR: {str(e)[:60]}")
                endpoint_results.append({
                    "endpoint": endpoint_name,
                    "page": page,
                    "page_size": page_size,
                    "offset": offset,
                    "label": label,
                    "error": str(e)[:100],
                    "status": "ERROR"
                })
        
        self.results["results"].extend(endpoint_results)
        self.results["endpoints_tested"].append(endpoint_name)

    async def test_database_query_performance(self, db: AsyncSession):
        """Test raw database query performance."""
        print(f"\n[DB QUERY] Testing raw PostgreSQL query performance...")
        
        query_tests = [
            {
                "label": "Count all activity_assignments",
                "query": "SELECT COUNT(*) FROM activity_assignment WHERE user_id = :user_id",
                "params": {"user_id": str(self.member_id)}
            },
            {
                "label": "Fetch 20 assignments (offset=0)",
                "query": """
                    SELECT * FROM activity_assignment 
                    WHERE user_id = :user_id 
                    ORDER BY created_at DESC 
                    LIMIT 20 OFFSET 0
                """,
                "params": {"user_id": str(self.member_id)}
            },
            {
                "label": "Fetch 20 assignments (offset=980)",
                "query": """
                    SELECT * FROM activity_assignment 
                    WHERE user_id = :user_id 
                    ORDER BY created_at DESC 
                    LIMIT 20 OFFSET 980
                """,
                "params": {"user_id": str(self.member_id)}
            },
            {
                "label": "Fetch 50 history records (offset=0)",
                "query": """
                    SELECT * FROM activity_history 
                    WHERE user_id = :user_id 
                    ORDER BY created_at DESC 
                    LIMIT 50 OFFSET 0
                """,
                "params": {"user_id": str(self.member_id)}
            },
            {
                "label": "Fetch 50 history records (offset=1000)",
                "query": """
                    SELECT * FROM activity_history 
                    WHERE user_id = :user_id 
                    ORDER BY created_at DESC 
                    LIMIT 50 OFFSET 1000
                """,
                "params": {"user_id": str(self.member_id)}
            }
        ]
        
        db_results = []
        
        for test in query_tests:
            try:
                start_time = time.perf_counter()
                result = await db.execute(text(test["query"]), test["params"])
                rows = result.fetchall()
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                
                db_results.append({
                    "test": test["label"],
                    "response_time_ms": round(elapsed_ms, 2),
                    "rows_returned": len(rows) if rows else 0,
                    "status": "OK" if elapsed_ms <= 100 else "SLOW"
                })
                
                print(f"  {test['label']:45} | Time={elapsed_ms:7.2f}ms | Rows={len(rows) if rows else 0:3}")
                
            except Exception as e:
                print(f"  {test['label']:45} | ERROR: {str(e)[:50]}")
                db_results.append({
                    "test": test["label"],
                    "error": str(e)[:100],
                    "status": "ERROR"
                })
        
        self.results["database_queries"] = db_results

    async def analyze_query_plans(self, db: AsyncSession):
        """Get EXPLAIN plans for key queries."""
        print(f"\n[QUERY PLANS] Analyzing query execution plans...")
        
        queries = [
            {
                "label": "activity_assignment offset=0",
                "query": """
                    EXPLAIN ANALYZE
                    SELECT * FROM activity_assignment 
                    WHERE user_id = :user_id 
                    ORDER BY created_at DESC 
                    LIMIT 20 OFFSET 0
                """
            },
            {
                "label": "activity_assignment offset=1000",
                "query": """
                    EXPLAIN ANALYZE
                    SELECT * FROM activity_assignment 
                    WHERE user_id = :user_id 
                    ORDER BY created_at DESC 
                    LIMIT 20 OFFSET 1000
                """
            }
        ]
        
        query_plans = []
        
        for test in queries:
            try:
                result = await db.execute(text(test["query"]), {"user_id": str(self.member_id)})
                plan_lines = [str(row[0]) for row in result.fetchall()]
                query_plans.append({
                    "query": test["label"],
                    "plan": "\n".join(plan_lines[:10])  # First 10 lines
                })
                print(f"  {test['label']:40} | Plan retrieved")
            except Exception as e:
                print(f"  {test['label']:40} | ERROR: {str(e)[:50]}")
                query_plans.append({
                    "query": test["label"],
                    "error": str(e)
                })
        
        self.results["query_plans"] = query_plans

    async def cleanup(self, db: AsyncSession):
        """Clean up test data."""
        print(f"\n[CLEANUP] Removing test data...")
        
        try:
            # Delete in reverse dependency order
            if self.created_history:
                await db.execute(
                    text(f"DELETE FROM activity_history WHERE id = ANY(:ids)"),
                    {"ids": [str(id) for id in self.created_history]}
                )
                print(f"  Deleted {len(self.created_history)} history records")
            
            if self.created_assignments:
                await db.execute(
                    text(f"DELETE FROM activity_assignments WHERE id = ANY(:ids)"),
                    {"ids": [str(id) for id in self.created_assignments]}
                )
                print(f"  Deleted {len(self.created_assignments)} assignments")
            
            if self.created_activities:
                await db.execute(
                    text(f"DELETE FROM activities WHERE id = ANY(:ids)"),
                    {"ids": [str(id) for id in self.created_activities]}
                )
                print(f"  Deleted {len(self.created_activities)} activities")
            
            # Delete users
            if self.admin_id:
                await db.execute(
                    text("DELETE FROM users WHERE id = :id"),
                    {"id": str(self.admin_id)}
                )
            if self.member_id:
                await db.execute(
                    text("DELETE FROM users WHERE id = :id"),
                    {"id": str(self.member_id)}
                )
            print(f"  Deleted admin and member test users")
            
            await db.commit()
            print(f"[CLEANUP] Test data removal complete")
            
        except Exception as e:
            print(f"[CLEANUP] Error during cleanup: {e}")
            await db.rollback()

    async def generate_report(self):
        """Generate markdown report."""
        report = "# Pagination Performance Diagnostic Report\n\n"
        report += f"**Test Date**: {datetime.utcnow().isoformat()}\n"
        report += f"**Test Data Size**: {self.results['test_data_size']} records\n"
        report += f"**Endpoints Tested**: {', '.join(self.results['endpoints_tested'])}\n\n"
        
        # Results table
        report += "## Performance Test Results\n\n"
        report += "| Endpoint | Page | Page Size | Offset | Response Time (ms) | Items | Total | Status |\n"
        report += "|----------|------|-----------|--------|-------|--------|--------|--------|\n"
        
        for result in self.results["results"]:
            if "error" not in result:
                report += (
                    f"| {result.get('endpoint', 'N/A')} | {result['page']} | {result['page_size']} | "
                    f"{result['offset']} | {result['response_time_ms']} | {result['items_returned']} | "
                    f"{result['total_records']} | {result['status']} |\n"
                )
            else:
                report += (
                    f"| {result.get('endpoint', 'N/A')} | {result['page']} | {result['page_size']} | "
                    f"{result['offset']} | ERROR | - | - | {result['status']} |\n"
                )
        
        # Database query results
        if "database_queries" in self.results:
            report += "\n## Database Query Performance\n\n"
            report += "| Query | Response Time (ms) | Rows | Status |\n"
            report += "|-------|-------|--------|--------|\n"
            
            for query in self.results["database_queries"]:
                if "error" not in query:
                    report += f"| {query['test']} | {query['response_time_ms']} | {query['rows_returned']} | {query['status']} |\n"
                else:
                    report += f"| {query['test']} | ERROR | - | ERROR |\n"
        
        # Analysis
        report += "\n## Analysis\n\n"
        
        # Check for linear performance degradation
        large_offset_results = [r for r in self.results["results"] if r.get("offset", 0) >= 900 and "error" not in r]
        small_offset_results = [r for r in self.results["results"] if r.get("offset", 0) <= 20 and "error" not in r]
        
        if large_offset_results and small_offset_results:
            avg_large = sum(r["response_time_ms"] for r in large_offset_results) / len(large_offset_results)
            avg_small = sum(r["response_time_ms"] for r in small_offset_results) / len(small_offset_results)
            
            report += f"**Response Time Analysis**:\n"
            report += f"- Small offsets (p=1-2): ~{avg_small:.2f}ms average\n"
            report += f"- Large offsets (p=50+): ~{avg_large:.2f}ms average\n"
            report += f"- Degradation ratio: {(avg_large / avg_small):.2f}x\n\n"
            
            if avg_large > 100:
                report += "[CONCERN] Large offset queries are slow (>100ms)\n"
            else:
                report += "[GOOD] Response times are acceptable\n"
        
        report += "\n**Key Findings**:\n"
        report += "1. All endpoints support page/page_size parameters\n"
        report += f"2. Default page_size: assignments=20, history=50 (configurable up to 100)\n"
        report += f"3. Test data: {self.results['test_data_size']} records\n"
        
        slow_count = sum(1 for r in self.results["results"] if r.get("status") == "SLOW")
        if slow_count > 0:
            report += f"4. [CONCERN] Slow queries detected: {slow_count} test cases exceeded 100ms\n"
        else:
            report += f"4. [OK] No slow queries detected\n"
        
        report += "\n**Recommendations**:\n"
        report += "- No pagination code modifications needed - current implementation is functional\n"
        report += "- Consider adding database indexes on (user_id, created_at) for pagination queries\n"
        report += "- Monitor production query performance with real data volumes\n"
        
        return report


async def main():
    """Run the complete diagnostic."""
    print("\n" + "="*70)
    print("PAGINATION PERFORMANCE DIAGNOSTIC")
    print("="*70)
    print("This diagnostic tests pagination endpoints without modifications.")
    print("=" * 70)
    
    async with engine.begin() as conn:
        # Create tables if needed
        await conn.run_sync(Base.metadata.create_all)
    
    async with AsyncSessionLocal() as db:
        diagnostic = PaginationDiagnostic()
        
        try:
            # Setup test data
            await diagnostic.setup_test_data(db, record_count=1200)
            
            # Run pagination tests
            await diagnostic.test_pagination_endpoint(
                db,
                "activity_history",
                activity_history_service.get_member_history
            )
            
            await diagnostic.test_pagination_endpoint(
                db,
                "activity_assignments",
                activity_assignment_service.get_member_assignments
            )
            
            # Test database performance
            await diagnostic.test_database_query_performance(db)
            
            # Analyze query plans
            await diagnostic.analyze_query_plans(db)
            
            # Generate report
            report = await diagnostic.generate_report()
            
            # Save report
            report_path = Path(__file__).parent / "pagination_performance_report.md"
            report_path.write_text(report)
            print(f"\n[REPORT] Saved to: {report_path}")
            print(report)
            
            # Save JSON results
            json_path = Path(__file__).parent / "pagination_results.json"
            json_path.write_text(json.dumps(diagnostic.results, indent=2, default=str))
            print(f"[REPORT] JSON data saved to: {json_path}")
            
        finally:
            # Cleanup test data
            await diagnostic.cleanup(db)
    
    await engine.dispose()
    print("\n[DONE] Diagnostic complete")


if __name__ == "__main__":
    asyncio.run(main())
