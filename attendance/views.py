from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from django.utils import timezone
from .models import Employee, WorkLocation, AttendanceRecord
from .serializers import (
    EmployeeSerializer, WorkLocationSerializer,
    AttendanceRecordSerializer, AttendanceCreateSerializer
)

class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return Employee.objects.all()
        return Employee.objects.filter(user=self.request.user)

    @action(detail=False, methods=['get'])
    def me(self, request):
        try:
            employee = Employee.objects.get(user=request.user)
            serializer = self.get_serializer(employee)
            return Response(serializer.data)
        except Employee.DoesNotExist:
            return Response(
                {"detail": "Employee profile not found"},
                status=status.HTTP_404_NOT_FOUND
            )

class IsAdminOrReadOnly(permissions.BasePermission):
    """Any authenticated user can read; only staff can create, edit or delete."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        return request.method in permissions.SAFE_METHODS or request.user.is_staff


class WorkLocationViewSet(viewsets.ModelViewSet):
    queryset = WorkLocation.objects.all()
    serializer_class = WorkLocationSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        if self.request.user.is_staff:
            return WorkLocation.objects.all()
        return WorkLocation.objects.filter(is_active=True)

class AttendanceRecordViewSet(viewsets.ModelViewSet):
    queryset = AttendanceRecord.objects.all()
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == 'create':
            return AttendanceCreateSerializer
        return AttendanceRecordSerializer

    def perform_create(self, serializer):
        # Attendance is always recorded for the requesting user's own employee profile.
        try:
            employee = Employee.objects.get(user=self.request.user)
        except Employee.DoesNotExist:
            raise NotFound("Employee profile not found")
        serializer.save(employee=employee)

    def get_queryset(self):
        if self.request.user.is_staff:
            return AttendanceRecord.objects.all()
        try:
            employee = Employee.objects.get(user=self.request.user)
            return AttendanceRecord.objects.filter(employee=employee)
        except Employee.DoesNotExist:
            return AttendanceRecord.objects.none()

    @action(detail=False, methods=['get'])
    def today(self, request):
        try:
            employee = Employee.objects.get(user=request.user)
            today = timezone.now().date()
            records = AttendanceRecord.objects.filter(
                employee=employee,
                timestamp__date=today
            ).order_by('timestamp')
            
            serializer = AttendanceRecordSerializer(records, many=True)
            return Response(serializer.data)
        except Employee.DoesNotExist:
            return Response(
                {"detail": "Employee profile not found"},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['post'])
    def mark_attendance(self, request):
        try:
            employee = Employee.objects.get(user=request.user)
            serializer = AttendanceCreateSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save(employee=employee)
                return Response(
                    AttendanceRecordSerializer(serializer.instance).data,
                    status=status.HTTP_201_CREATED
                )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Employee.DoesNotExist:
            return Response(
                {"detail": "Employee profile not found"},
                status=status.HTTP_404_NOT_FOUND
            )
