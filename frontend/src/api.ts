export type Dish = {
  id: string;
  name: string;
  restaurant_name: string;
  cuisine: string;
  price: number;
  eta_minutes: number;
  rating: number;
  spice_level: number;
  veg_type: string;
  jain_friendly: boolean;
  allergens: string[];
  flagged_allergens: string[];
  quantity: number;
  subtotal: number;
};
export type Cart = {
  items: Dish[];
  total: number;
  budget: number | null;
  budget_ok: boolean;
  limits?: Record<string, any>;
  group_meal?: boolean;
  allergen_ok: boolean;
  diet_ok: boolean;
  available: boolean;
  constraints_ok: boolean;
  eta_minutes: number;
  version: number;
};
export type Profile = {
  id: string;
  email: string;
  city: string;
  diet: string;
  name: string;
  address: string;
  budget: number | null;
  allergens: string[];
  lat: number | null;
  lng: number | null;
};
export type Order = Cart & {
  order_id: string;
  status: string;
  can_cancel: boolean;
  timeline: { status: string; at: string }[];
};
export type ChatLine = {
  role: string;
  text: string;
  trace?: string[];
  dishes?: Dish[];
  approve?: boolean;
  plan?: Record<string, any>;
};
export function headers() {
  return {
    "Content-Type": "application/json",
    Authorization: "Bearer " + (sessionStorage.getItem("token") || ""),
  };
}
async function checked(resp: Response) {
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({}));
    throw Error(
      err.detail || "Request failed. Check your connection and sign in again.",
    );
  }
  return resp;
}
export async function api(path: string, method = "GET", data?: unknown) {
  const res = await checked(
    await fetch("/api/" + path, {
      method,
      headers: headers(),
      body: JSON.stringify(data),
    }),
  );
  return res.json();
}
export async function events(
  path: string,
  signal: AbortSignal,
  receive: (name: string, data: any) => void,
  message?: string,
) {
  const res = await checked(
    await fetch("/api/" + path, {
      signal,
      method: message ? "POST" : "GET",
      headers: headers(),
      body: message ? JSON.stringify({ message }) : undefined,
    }),
  );
  const reader = res.body!.pipeThrough(new TextDecoderStream()).getReader();
  let buf = "";
  while (true) {
    const chunk = await reader.read();
    if (chunk.done) break;
    buf += chunk.value;
    const frames = buf.split("\n\n");
    buf = frames.pop()!;
    for (const frame of frames) {
      const [event, data] = frame.split("\n");
      receive(event.slice(7), JSON.parse(data.slice(6)));
    }
  }
}
