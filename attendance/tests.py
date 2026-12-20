import secrets

from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from .models import AttendanceRecord, Employee, WorkLocation

# Points around a Bengaluru office.
OFFICE = (12.9756, 77.6050)
NEARBY = (12.9757, 77.6051)  # ~15 m away
FAR = (12.9784, 77.6408)     # ~3.9 km away

# Throwaway credential generated per test run.
TEST_PASSWORD = secrets.token_urlsafe(16)


class HaversineTests(TestCase):
    def test_zero_distance(self):
        self.assertAlmostEqual(AttendanceRecord.calculate_distance(*OFFICE, *OFFICE), 0.0)

    def test_known_distance(self):
        # One degree of latitude is ~111.2 km on a 6371 km sphere.
        d = AttendanceRecord.calculate_distance(0, 0, 1, 0)
        self.assertAlmostEqual(d, 111_195, delta=10)


class AttendanceApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('asha', password=TEST_PASSWORD)
        self.employee = Employee.objects.create(
            user=self.user, employee_id='E001', department='Eng', designation='SDE'
        )
        self.office = WorkLocation.objects.create(
            name='HQ', address='MG Road', latitude=OFFICE[0], longitude=OFFICE[1], radius=100
        )
        self.client = APIClient()
        token = self.client.post(
            '/api/token/', {'username': 'asha', 'password': TEST_PASSWORD}, format='json'
        ).json()['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    def mark(self, lat, lon):
        return self.client.post('/api/attendance/mark_attendance/', {
            'attendance_type': 'CHECK_IN', 'work_location': self.office.id,
            'latitude': lat, 'longitude': lon,
        }, format='json')

    def test_check_in_inside_geofence_is_verified(self):
        res = self.mark(*NEARBY)
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.json()['status'], 'VERIFIED')

    def test_check_in_outside_geofence_is_flagged(self):
        res = self.mark(*FAR)
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.json()['status'], 'OUTSIDE_RANGE')

    def test_cannot_mark_for_another_employee(self):
        other = User.objects.create_user('ravi', password=TEST_PASSWORD)
        other_emp = Employee.objects.create(
            user=other, employee_id='E002', department='Ops', designation='Lead'
        )
        res = self.client.post('/api/attendance/', {
            'employee': other_emp.id, 'attendance_type': 'CHECK_IN',
            'work_location': self.office.id, 'latitude': NEARBY[0], 'longitude': NEARBY[1],
        }, format='json')
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(AttendanceRecord.objects.get().employee, self.employee)

    def test_only_staff_can_add_locations(self):
        payload = {'name': 'Annex', 'address': 'X', 'latitude': 1, 'longitude': 1, 'radius': 50}
        self.assertEqual(self.client.post('/api/locations/', payload, format='json').status_code, 403)
        self.user.is_staff = True
        self.user.save()
        self.assertEqual(self.client.post('/api/locations/', payload, format='json').status_code, 201)

    def test_today_lists_own_records(self):
        self.mark(*NEARBY)
        res = self.client.get('/api/attendance/today/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 1)

    def test_requires_auth(self):
        self.assertEqual(APIClient().get('/api/attendance/').status_code, 401)
