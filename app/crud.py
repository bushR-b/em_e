from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from datetime import datetime, timedelta
import secrets
from app.auth import get_password_hash, verify_password
from app.models.session import UserSession
from app.models.businesselement import BusinessElement
from app.models.role import Role
from app.models.rolerule import RoleRule
from app.models.user import User
from app.schemas.businesselement import BusinessElementCreate
from app.schemas.permission import PermissionType
from app.schemas.role import RoleCreate
from app.schemas.rule import RuleCreate, RuleUpdate
from app.schemas.user import UserCreate, UserUpdate

# Пользователь CRUD
def get_user(db: Session, user_id: int):
    return db.query(User).filter(User.id == user_id).first()

def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()

def get_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(User).filter(
    User.is_deleted == False
    ).offset(skip).limit(limit).all()

def create_user(db: Session, user: UserCreate):
    hashed_password = get_password_hash(user.password)
    db_user = User(
        first_name=user.first_name,
        last_name=user.last_name,
        middle_name=user.middle_name,
        email=user.email,
        hashed_password=hashed_password,
        role_id=user.role_id,
        is_active=True,
        is_deleted=False
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user(db: Session, user_id: int, user_update: UserUpdate, current_hashed_password: str = None):
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    
    update_data = user_update.dict(exclude_unset=True)
    
    # Проверка пароля при смене email
    if 'email' in update_data and update_data['email'] != db_user.email:
        if not current_hashed_password:
            raise ValueError("Current password required to change email")
        if not verify_password(user_update.current_password, current_hashed_password):
            raise ValueError("Incorrect current password")
    
    # Смена пароля
    if user_update.new_password:
        if not current_hashed_password:
            raise ValueError("Current password required to change password")
        if not verify_password(user_update.current_password, current_hashed_password):
            raise ValueError("Incorrect current password")
        update_data['hashed_password'] = get_password_hash(user_update.new_password)
        # Удаляем поля пароля из update_data
        if 'current_password' in update_data:
            del update_data['current_password']
        if 'new_password' in update_data:
            del update_data['new_password']
    
    # Удаляем None значения
    update_data = {k: v for k, v in update_data.items() if v is not None and k not in ['current_password', 'new_password']}
    
    for field, value in update_data.items():
        setattr(db_user, field, value)
    
    db.commit()
    db.refresh(db_user)
    return db_user

def soft_delete_user(db: Session, user_id: int):
    db_user = get_user(db, user_id)
    if not db_user:
        return False
    
    db_user.is_active = False
    db_user.is_deleted = True
    db.commit()
    return True

def authenticate_user(db: Session, email: str, password: str):
    user = get_user_by_email(db, email)
    if not user:
        return False
    if not user.is_active or user.is_deleted:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user

# Сессия CRUD
def create_session(db: Session, user_id: int, expires_delta: timedelta = None):
    if expires_delta is None:
        expires_delta = timedelta(days=7)
    
    expires_at = datetime.utcnow() + expires_delta
    session_id = secrets.token_urlsafe(32)
    
    # Используем новое имя модели
    db_session = UserSession(
        session_id=session_id,
        user_id=user_id,
        expires_at=expires_at,
        is_active=True
    )
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session

def get_session(db: Session, session_id: str):
    return db.query(UserSession).filter(
        UserSession.session_id == session_id,
        UserSession.is_active == True,
        UserSession.expires_at > datetime.utcnow()
    ).first()

def delete_session(db: Session, session_id: str):
    db_session = get_session(db, session_id)
    if not db_session:
        return False
    
    db_session.is_active = False
    db.commit()
    return True

def delete_all_user_sessions(db: Session, user_id: int):
    sessions = db.query(UserSession).filter(
        UserSession.user_id == user_id,
        UserSession.is_active == True
    ).all()
    
    for session in sessions:
        session.is_active = False
    
    db.commit()
    return len(sessions)

# Роль CRUD
def get_role(db: Session, role_id: int):
    return db.query(Role).filter(Role.id == role_id).first()

def get_roles(db: Session, skip: int = 0, limit: int = 100):
    return db.query(Role).offset(skip).limit(limit).all()

def create_role(db: Session, role: RoleCreate):
    db_role = Role(**role.dict())
    db.add(db_role)
    db.commit()
    db.refresh(db_role)
    return db_role

def update_role(db: Session, role_id: int, role_update: RoleCreate):
    db_role = get_role(db, role_id)
    if not db_role:
        return None
    
    for field, value in role_update.dict().items():
        setattr(db_role, field, value)
    
    db.commit()
    db.refresh(db_role)
    return db_role

def delete_role(db: Session, role_id: int):
    db_role = get_role(db, role_id)
    if not db_role:
        return False
    
    db.delete(db_role)
    db.commit()
    return True

# CRUD бизнес элементов 
def get_business_element(db: Session, element_id: int):
    return db.query(BusinessElement).filter(BusinessElement.id == element_id).first()

def get_business_element_by_name(db: Session, name: str):
    return db.query(BusinessElement).filter(BusinessElement.name == name).first()

def get_business_elements(db: Session, skip: int = 0, limit: int = 100):
    return db.query(BusinessElement).offset(skip).limit(limit).all()

def create_business_element(db: Session, element: BusinessElementCreate):
    db_element = BusinessElement(**element.dict())
    db.add(db_element)
    db.commit()
    db.refresh(db_element)
    return db_element

# Правила CRUD
def get_rule(db: Session, rule_id: int):
    return db.query(RoleRule).filter(RoleRule.id == rule_id).first()

def get_rules_by_role(db: Session, role_id: int):
    return db.query(RoleRule).filter(RoleRule.role_id == role_id).all()

def get_rule_by_role_element(db: Session, role_id: int, element_id: int):
    return db.query(RoleRule).filter(
        RoleRule.role_id == role_id,
        RoleRule.element_id == element_id
    ).first()

def get_rules(db: Session, skip: int = 0, limit: int = 100):
    return db.query(RoleRule).offset(skip).limit(limit).all()

def create_rule(db: Session, rule: RuleCreate):
    # Проверяем, существует ли уже правило
    existing_rule = get_rule_by_role_element(db, rule.role_id, rule.element_id)
    if existing_rule:
        # Обновляем существующее правило
        for field, value in rule.dict().items():
            if field not in ['id', 'role_id', 'element_id']:
                setattr(existing_rule, field, value)
        db.commit()
        db.refresh(existing_rule)
        return existing_rule
    
    db_rule = RoleRule(**rule.dict())
    db.add(db_rule)
    db.commit()
    db.refresh(db_rule)
    return db_rule

def update_rule(db: Session, rule_id: int, rule_update: RuleUpdate):
    db_rule = get_rule(db, rule_id)
    if not db_rule:
        return None
    
    update_data = rule_update.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(db_rule, field, value)
    
    db.commit()
    db.refresh(db_rule)
    return db_rule

def delete_rule(db: Session, rule_id: int):
    db_rule = get_rule(db, rule_id)
    if not db_rule:
        return False
    
    db.delete(db_rule)
    db.commit()
    return True

# Проверка разрешений
def check_permission(db: Session, user_id: int, element_name: str, permission_type: PermissionType, resource_id: int = None):
    """
    Проверяет, есть ли у пользователя указанное разрешение.
    
    Логика проверки owner:
    - Если permission_type заканчивается на '_all' - проверяем глобальное право
    - Иначе проверяем обычное право + проверка owner если передан resource_id
    """
    user = get_user(db, user_id)
    if not user or not user.is_active or user.is_deleted:
        return False
    
    element = get_business_element_by_name(db, element_name)
    if not element:
        return False
    
    rule = get_rule_by_role_element(db, user.role_id, element.id)
    if not rule:
        return False
    
    # Маппинг типов разрешений на поля в таблице
    permission_mapping = {
        PermissionType.READ: 'read_permission',
        PermissionType.READ_ALL: 'read_all_permission',
        PermissionType.CREATE: 'create_permission',
        PermissionType.UPDATE: 'update_permission',
        PermissionType.UPDATE_ALL: 'update_all_permission',
        PermissionType.DELETE: 'delete_permission',
        PermissionType.DELETE_ALL: 'delete_all_permission',
    }
    
    field_name = permission_mapping.get(permission_type)
    if not field_name:
        return False
    
    has_permission = getattr(rule, field_name, False)
    
    # Если это право на все ресурсы или у нас нет resource_id для проверки owner
    if '_all' in permission_type.value or resource_id is None:
        return has_permission
    
    # Для прав без _all нужна дополнительная проверка owner
    # В реальном приложении здесь бы делался запрос к таблице ресурса
    # Для демо просто возвращаем True если есть обычное право
    return has_permission