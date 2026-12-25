// LUZZY AI — nettoyage du stockage d'un compte supprimé, quelle que soit l'origine de la suppression
// (application, tableau de bord Supabase, API admin).
//
// Appelée par le trigger SQL private.enqueue_account_cleanup (pg_net) et relancée par pg_cron tant que
// la file n'est pas vidée. Sans authentification JWT, donc sans pouvoir sur un compte existant :
// la fonction refuse d'agir si l'utilisateur existe encore dans Supabase Auth.

const SUPABASE_URL = Deno.env.get("SUPABASE_URL")!;
const SERVICE_ROLE_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;

const BUCKET = "avatars";
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const MAX_BODY_BYTES = 512;
const LIST_LIMIT = 100;

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function serviceFetch(path: string, init: RequestInit = {}): Promise<Response> {
  return fetch(`${SUPABASE_URL}${path}`, {
    ...init,
    headers: {
      apikey: SERVICE_ROLE_KEY,
      Authorization: `Bearer ${SERVICE_ROLE_KEY}`,
      "Content-Type": "application/json",
      ...(init.headers ?? {}),
    },
  });
}

Deno.serve(async (req: Request): Promise<Response> => {
  if (req.method !== "POST") return json(405, { error: "method_not_allowed" });

  const raw = await req.text();
  if (raw.length > MAX_BODY_BYTES) return json(413, { error: "payload_too_large" });

  let userId: unknown;
  try {
    userId = (JSON.parse(raw) as { user_id?: unknown }).user_id;
  } catch {
    return json(400, { error: "invalid_json" });
  }
  if (typeof userId !== "string" || !UUID_PATTERN.test(userId)) {
    return json(400, { error: "invalid_user_id" });
  }

  // 1. Le compte doit avoir disparu de Supabase Auth.
  const lookup = await serviceFetch(`/auth/v1/admin/users/${userId}`, { method: "GET" });
  if (lookup.status !== 404) {
    await lookup.body?.cancel();
    return lookup.ok ? json(409, { error: "account_still_exists" }) : json(502, { error: "auth_lookup_failed" });
  }
  await lookup.body?.cancel();

  // 2. Fichiers du dossier de l'utilisateur (photo de profil), par pages de 100.
  for (let guard = 0; guard < 20; guard++) {
    const listed = await serviceFetch(`/storage/v1/object/list/${BUCKET}`, {
      method: "POST",
      body: JSON.stringify({ prefix: userId, limit: LIST_LIMIT, offset: 0 }),
    });
    if (!listed.ok) {
      await listed.body?.cancel();
      return json(502, { error: "storage_list_failed" });
    }
    const files = (await listed.json()) as { name?: unknown }[];
    const paths = files
      .map((file) => file.name)
      .filter((name): name is string => typeof name === "string" && name.length > 0)
      .map((name) => `${userId}/${name}`);
    if (paths.length === 0) break;

    const removed = await serviceFetch(`/storage/v1/object/${BUCKET}`, {
      method: "DELETE",
      body: JSON.stringify({ prefixes: paths }),
    });
    if (!removed.ok) {
      await removed.body?.cancel();
      return json(502, { error: "storage_delete_failed" });
    }
    await removed.body?.cancel();
    if (paths.length < LIST_LIMIT) break;
  }

  // 3. Fin de la file (rpc réservée au rôle service_role).
  const marked = await serviceFetch("/rest/v1/rpc/mark_account_cleanup_done", {
    method: "POST",
    body: JSON.stringify({ p_user_id: userId }),
  });
  await marked.body?.cancel();
  if (!marked.ok) return json(502, { error: "queue_update_failed" });

  return json(200, { cleaned: true });
});
