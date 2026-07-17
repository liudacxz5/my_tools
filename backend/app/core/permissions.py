from typing import List, Dict

# 定义角色常量
ROLE_SUPERUSER = "superuser"
ROLE_ADMIN = "admin"
ROLE_USER = "user"
ROLE_GUEST = "guest"

# 权限配置表
# Key: 资源标识 (通常对应 API 路由前缀或 Tag)
# Value: 允许访问的角色列表
# 注意：superuser 默认拥有所有权限，不需要在这里显式列出
RESOURCE_PERMISSIONS: Dict[str, List[str]] = {
    "gallery": [ROLE_ADMIN, ROLE_USER],  # 图库：管理员和普通用户
    "crawler": [ROLE_ADMIN],      # 爬虫：仅限管理员
    "upload": [ROLE_ADMIN],       # 上传：仅限管理员
    "tools": [ROLE_ADMIN, ROLE_USER], # 工具：管理员和普通用户
    "news60s": [ROLE_ADMIN, ROLE_USER, ROLE_GUEST], # 新闻：所有人
    "games": [ROLE_ADMIN, ROLE_USER], # 小游戏：管理员和普通用户
}

def check_permission(user_role: str, resource: str) -> bool:
    """
    检查用户角色是否有权访问指定资源
    """
    # 1. 超级管理员拥有所有权限
    if user_role == ROLE_SUPERUSER:
        return True
    
    # 2. 获取该资源允许的角色列表
    allowed_roles = RESOURCE_PERMISSIONS.get(resource, [])
    
    # 3. 如果资源未配置权限，默认拒绝（安全起见）
    # 或者你可以策略改为默认允许： if not allowed_roles: return True
    if not allowed_roles:
        return False
        
    # 4. 检查角色是否在允许列表中
    return user_role in allowed_roles