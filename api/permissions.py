from rest_framework.permissions import BasePermission


class RolePermission(BasePermission):

    roles = ()

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        return user.role in self.roles or ("admin" in self.roles and user.is_platform_admin)


class IsWorker(RolePermission):
    roles = ("worker",)


class IsEmployer(RolePermission):
    roles = ("employer",)


class IsEmployerOrAdmin(RolePermission):
    roles = ("employer", "admin")


class IsPlatformAdmin(RolePermission):
    roles = ("admin",)
