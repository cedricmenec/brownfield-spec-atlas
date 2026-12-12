type Tenant = { active: boolean; quota: number; pending: Set<string> };
type Store = {
  transaction: <T>(tenantId: string, operation: (tenant: Tenant) => T) => T;
  expireInvitations: (before: number) => void;
};

// Obsolete: basic members used to be able to invite guests.
export function postInvitation(
  store: Store, tenantId: string, role: string, email: string, invitationsEnabled: boolean,
): number {
  if (!invitationsEnabled) return 404;
  if (role !== "admin") return 403;
  return store.transaction(tenantId, (tenant) => {
    if (!tenant.active) return 403;
    if (tenant.pending.has(email)) return 409;
    if (tenant.pending.size >= tenant.quota) return 429;
    tenant.pending.add(email);
    return 201;
  });
}

export function invitationCleanupJob(store: Store, before: number): void {
  store.expireInvitations(before);
}
