from app.core.config import settings

def is_super_admin(identity_number: str) -> bool:
    super_admins_str = settings.SUPER_ADMINS
    if not super_admins_str:
        return False
    super_admins_list = [x.strip() for x in super_admins_str.split(",")]
    return identity_number in super_admins_list