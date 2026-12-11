"""
Phase 2 End-to-End Testing Script

This script tests the complete Phase 2 attendance lifecycle:
1. Check-in
2. Location updates (inside/outside boundary)
3. Leave/return detection
4. Check-out with duration calculation
5. Live status monitoring
6. Excel report generation

Run this script to validate Phase 2 implementation.
"""

import requests
import json
import time
from datetime import datetime, timedelta
from typing import Dict, Optional

# Configuration
BASE_URL = "http://localhost:8000"
ADMIN_EMAIL = "admin@innotech.com"
ADMIN_PASSWORD = "admin123"
MEMBER_EMAIL = "member@innotech.com"
MEMBER_PASSWORD = "member123"

# Test boundary coordinates (InnoTech Hub example)
VENUE_CENTER = {"lat": 17.385044, "lng": 78.486671}
INSIDE_POINT = {"lat": 17.385044, "lng": 78.486671}  # At center
OUTSIDE_POINT = {"lat": 17.390000, "lng": 78.490000}  # ~500m away

class Phase2Tester:
    def __init__(self):
        self.admin_token: Optional[str] = None
        self.member_token: Optional[str] = None
        self.session_id: Optional[str] = None
        self.attendance_id: Optional[str] = None
        self.test_results = []
    
    def log(self, test_name: str, passed: bool, message: str = ""):
        """Log test result."""
        status = "[PASS]" if passed else "[FAIL]"
        result = f"{status} - {test_name}"
        if message:
            result += f": {message}"
        print(result)
        self.test_results.append({"test": test_name, "passed": passed, "message": message})
    
    def login_admin(self) -> bool:
        """Test: Admin login."""
        try:
            response = requests.post(
                f"{BASE_URL}/auth/login",
                json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
            )
            if response.status_code == 200:
                self.admin_token = response.json()["access_token"]
                self.log("Admin Login", True, f"Token: {self.admin_token[:20]}...")
                return True
            else:
                self.log("Admin Login", False, f"Status {response.status_code}")
                return False
        except Exception as e:
            self.log("Admin Login", False, str(e))
            return False
    
    def login_member(self) -> bool:
        """Test: Member login."""
        try:
            response = requests.post(
                f"{BASE_URL}/auth/login",
                json={"email": MEMBER_EMAIL, "password": MEMBER_PASSWORD}
            )
            if response.status_code == 200:
                self.member_token = response.json()["access_token"]
                self.log("Member Login", True, f"Token: {self.member_token[:20]}...")
                return True
            else:
                self.log("Member Login", False, f"Status {response.status_code}")
                return False
        except Exception as e:
            self.log("Member Login", False, str(e))
            return False
    
    def create_test_session(self) -> bool:
        """Test: Create session with GEOJSON boundary and open it."""
        try:
            # Create a simple polygon around the venue (approximately 100m radius)
            polygon_coords = [
                [78.486571, 17.385144],  # NW
                [78.486771, 17.385144],  # NE
                [78.486771, 17.384944],  # SE
                [78.486571, 17.384944],  # SW
                [78.486571, 17.385144]   # Close the ring
            ]
            
            session_data = {
                "title": "Phase 2 Test Session",
                "purpose": "Automated testing",
                "date": datetime.now().date().isoformat(),
                "start_time": (datetime.now() - timedelta(minutes=30)).isoformat(),
                "end_time": (datetime.now() + timedelta(hours=2)).isoformat(),
                "grace_period_minutes": 10,
                "boundary_type": "GEOJSON",
                "boundary": {
                    "type": "Polygon",
                    "coordinates": [polygon_coords]
                },
                "gps_update_interval": 15,
                "outside_grace_period": 15,
                "auto_timeout_minutes": 30
            }
            
            response = requests.post(
                f"{BASE_URL}/sessions",
                json=session_data,
                headers={"Authorization": f"Bearer {self.admin_token}"}
            )
            
            if response.status_code == 201:
                self.session_id = response.json()["id"]
                
                # Open the session using direct database connection
                # (No API endpoint exists for opening sessions yet)
                import psycopg
                
                conn_str = "postgresql://postgres:24BK1A66Y1@localhost:5432/attendance_app_dev"
                with psycopg.connect(conn_str) as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            "UPDATE sessions SET status = %s::session_status WHERE id = %s",
                            ('OPEN', self.session_id)
                        )
                        conn.commit()
                
                self.log("Create Session", True, f"Session ID: {self.session_id} (opened)")
                return True
            else:
                self.log("Create Session", False, f"Status {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log("Create Session", False, str(e))
            return False
    
    def check_in(self) -> bool:
        """Test: Member check-in."""
        try:
            # Create dummy photo file
            files = {
                'photo': ('test.jpg', b'fake image data', 'image/jpeg')
            }
            data = {
                'session_id': self.session_id,
                'latitude': INSIDE_POINT["lat"],
                'longitude': INSIDE_POINT["lng"],
                'gps_accuracy_meters': 10.0
            }
            
            response = requests.post(
                f"{BASE_URL}/attendance/check-in",
                data=data,
                files=files,
                headers={"Authorization": f"Bearer {self.member_token}"}
            )
            
            if response.status_code == 201:
                self.attendance_id = response.json()["id"]
                self.log("Check-in", True, f"Attendance ID: {self.attendance_id}")
                return True
            else:
                self.log("Check-in", False, f"Status {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log("Check-in", False, str(e))
            return False
    
    def submit_location_inside(self) -> bool:
        """Test: Submit location update (inside boundary)."""
        try:
            location_data = {
                "attendance_id": self.attendance_id,
                "latitude": INSIDE_POINT["lat"],
                "longitude": INSIDE_POINT["lng"],
                "accuracy": 10.0,
                "provider": "gps",
                "captured_at": datetime.now().isoformat()
            }
            
            response = requests.post(
                f"{BASE_URL}/presence/location",
                json=location_data,
                headers={"Authorization": f"Bearer {self.member_token}"}
            )
            
            if response.status_code == 200:
                data = response.json()
                inside = data["data"]["inside_boundary"]
                status = data["data"]["status"]
                self.log("Location Update (Inside)", inside, f"Status: {status}")
                return inside
            else:
                self.log("Location Update (Inside)", False, f"Status {response.status_code}")
                return False
        except Exception as e:
            self.log("Location Update (Inside)", False, str(e))
            return False
    
    def submit_location_outside(self) -> bool:
        """Test: Submit location update (outside boundary) - triggers LEFT."""
        try:
            location_data = {
                "attendance_id": self.attendance_id,
                "latitude": OUTSIDE_POINT["lat"],
                "longitude": OUTSIDE_POINT["lng"],
                "accuracy": 10.0,
                "provider": "gps",
                "captured_at": datetime.now().isoformat()
            }
            
            response = requests.post(
                f"{BASE_URL}/presence/location",
                json=location_data,
                headers={"Authorization": f"Bearer {self.member_token}"}
            )
            
            if response.status_code == 200:
                data = response.json()
                inside = data["data"]["inside_boundary"]
                status = data["data"]["status"]
                self.log("Location Update (Outside)", not inside, f"Status: {status}")
                return not inside
            else:
                self.log("Location Update (Outside)", False, f"Status {response.status_code}")
                return False
        except Exception as e:
            self.log("Location Update (Outside)", False, str(e))
            return False
    
    def check_presence_timeline(self) -> bool:
        """Test: Get presence timeline."""
        try:
            response = requests.get(
                f"{BASE_URL}/presence/{self.attendance_id}",
                headers={"Authorization": f"Bearer {self.member_token}"}
            )
            
            if response.status_code == 200:
                data = response.json()
                event_count = len(data["events"])
                self.log("Presence Timeline", event_count > 0, f"{event_count} events")
                return event_count > 0
            else:
                error_detail = response.text[:200] if len(response.text) > 200 else response.text
                self.log("Presence Timeline", False, f"Status {response.status_code}: {error_detail}")
                return False
        except Exception as e:
            self.log("Presence Timeline", False, str(e))
            return False
    
    def check_out(self) -> bool:
        """Test: Member check-out with duration calculation."""
        try:
            checkout_data = {
                "attendance_id": self.attendance_id,
                "latitude": INSIDE_POINT["lat"],
                "longitude": INSIDE_POINT["lng"],
                "accuracy": 10.0,
                "captured_at": datetime.now().isoformat()
            }
            
            response = requests.post(
                f"{BASE_URL}/attendance/check-out",
                json=checkout_data,
                headers={"Authorization": f"Bearer {self.member_token}"}
            )
            
            if response.status_code == 200:
                data = response.json()
                duration = data.get("attendance_duration_minutes")
                outside_duration = data.get("outside_duration_minutes")
                checked_out = data.get("checked_out")
                
                message = f"Duration: {duration}min, Outside: {outside_duration}min, Checked out: {checked_out}"
                self.log("Check-out", checked_out == True, message)
                return checked_out == True
            else:
                self.log("Check-out", False, f"Status {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log("Check-out", False, str(e))
            return False
    
    def check_live_status(self) -> bool:
        """Test: Admin views live status."""
        try:
            response = requests.get(
                f"{BASE_URL}/sessions/{self.session_id}/live-status",
                headers={"Authorization": f"Bearer {self.admin_token}"}
            )
            
            if response.status_code == 200:
                data = response.json()
                total = data["total_checked_in"]
                checked_out = data["checked_out_count"]
                self.log("Live Status", True, f"Total: {total}, Checked out: {checked_out}")
                return True
            else:
                error_detail = response.text[:200] if len(response.text) > 200 else response.text
                self.log("Live Status", False, f"Status {response.status_code}: {error_detail}")
                return False
        except Exception as e:
            self.log("Live Status", False, str(e))
            return False
    
    def generate_report(self) -> bool:
        """Test: Generate Excel report."""
        try:
            response = requests.get(
                f"{BASE_URL}/reports/attendance.xlsx",
                params={"session_id": self.session_id},
                headers={"Authorization": f"Bearer {self.admin_token}"}
            )
            
            if response.status_code == 200:
                # Save file for manual inspection
                with open("test_report.xlsx", "wb") as f:
                    f.write(response.content)
                size = len(response.content)
                self.log("Excel Report", True, f"Generated {size} bytes -> test_report.xlsx")
                return True
            else:
                error_detail = response.text[:200] if len(response.text) > 200 else response.text
                self.log("Excel Report", False, f"Status {response.status_code}: {error_detail}")
                return False
        except Exception as e:
            self.log("Excel Report", False, str(e))
            return False
    
    def run_all_tests(self):
        """Run complete Phase 2 test suite."""
        print("\n" + "="*60)
        print("Phase 2 Backend - End-to-End Testing")
        print("="*60 + "\n")
        
        # Authentication
        print("[AUTH] Authentication Tests")
        if not self.login_admin():
            print("\n[FAIL] Admin login failed. Stopping tests.")
            return
        if not self.login_member():
            print("\n[FAIL] Member login failed. Stopping tests.")
            return
        
        # Session Management
        print("\n[SESSION] Session Management Tests")
        if not self.create_test_session():
            print("\n[FAIL] Session creation failed. Stopping tests.")
            return
        
        # Attendance Check-in
        print("\n[CHECKIN] Attendance Check-in Tests")
        if not self.check_in():
            print("\n[FAIL] Check-in failed. Stopping tests.")
            return
        
        # Presence Monitoring
        print("\n[PRESENCE] Presence Monitoring Tests")
        self.submit_location_inside()
        time.sleep(2)  # Simulate time passing
        self.submit_location_outside()
        time.sleep(2)
        self.submit_location_inside()  # Return inside
        time.sleep(2)
        self.check_presence_timeline()
        
        # Check-out
        print("\n[CHECKOUT] Check-out Tests")
        self.check_out()
        
        # Live Monitoring
        print("\n[LIVE] Live Monitoring Tests")
        self.check_live_status()
        
        # Reporting
        print("\n[REPORT] Reporting Tests")
        self.generate_report()
        
        # Summary
        print("\n" + "="*60)
        print("Test Summary")
        print("="*60)
        passed = sum(1 for r in self.test_results if r["passed"])
        total = len(self.test_results)
        print(f"Passed: {passed}/{total}")
        print(f"Success Rate: {(passed/total*100):.1f}%")
        
        if passed == total:
            print("\n[SUCCESS] All tests passed!")
        else:
            print("\n[WARNING] Some tests failed. Review output above.")
        
        print("\n" + "="*60 + "\n")


if __name__ == "__main__":
    tester = Phase2Tester()
    tester.run_all_tests()
