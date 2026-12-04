export type Role = "ADMIN" | "ANALYST" | "VIEWER";

export type Permission =
  | "videos:read"
  | "videos:write"
  | "jobs:read"
  | "jobs:write"
  | "artifacts:read"
  | "admin:manage";

const ROLE_PERMISSIONS: Record<Role, readonly Permission[]> = {
  ADMIN: [
    "videos:read",
    "videos:write",
    "jobs:read",
    "jobs:write",
    "artifacts:read",
    "admin:manage",
  ],
  ANALYST: ["videos:read", "videos:write", "jobs:read", "jobs:write", "artifacts:read"],
  VIEWER: ["videos:read", "jobs:read", "artifacts:read"],
};

export function hasPermission(role: Role | undefined, permission: Permission): boolean {
  if (!role) return false;
  return ROLE_PERMISSIONS[role].includes(permission);
}

export function canWrite(role: Role | undefined): boolean {
  return hasPermission(role, "videos:write");
}
