"""CLI script to seed default RBAC roles and create an Admin account."""

import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agrimind import create_app
from agrimind.common.security import hash_password
from agrimind.extensions import db
from agrimind.repositories.user_repository import RoleRepository, UserRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.rbac_service import RbacService


def main():
    parser = argparse.ArgumentParser(description="Create an AgriMind administrator account.")
    parser.add_argument("--email", required=True, help="Admin email address")
    parser.add_argument("--name", required=True, help="Admin full name")
    parser.add_argument("--password", required=False, help="Admin password (prompted if omitted)")
    args = parser.parse_args()

    password = args.password or getpass.getpass("Admin password: ")
    if len(password) < 8:
        print("Error: Password must be at least 8 characters.", file=sys.stderr)
        sys.exit(1)

    app = create_app("development")
    with app.app_context():
        RbacService.ensure_default_roles()
        if UserRepository.get_by_email(args.email):
            print(f"Admin/user with email {args.email} already exists.")
            sys.exit(0)

        admin_role = RoleRepository.get_by_name("admin")
        user = UserRepository.create_user(
            full_name=args.name,
            email=args.email,
            password_hash=hash_password(password),
            role=admin_role,
            is_active=True,
        )
        db.session.flush()
        AuditService.log(
            action="user.create_cli_admin",
            entity_type="user",
            entity_id=user.id,
            actor=user,
            details={"email": user.email},
        )
        db.session.commit()
        print(f"Created admin user #{user.id}: {user.email}")


if __name__ == "__main__":
    main()
