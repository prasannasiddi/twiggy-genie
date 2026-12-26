
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export interface EvalTokenProfile {
  diet: "veg" | "jain" | "eggetarian" | "nonveg";
  allergens: string[];
  city: string;
  budget: number;
  latitude?: number;
  longitude?: number;
}

export interface EvalTokenResponse {
  token: string;
}

export interface UserProfile {
  id: string;
  name: string;
  email?: string;
  diet: string;
  allergens: string[];
  city: string;
  address?: string | null;
  default_budget: number;
  latitude?: number | null;
  longitude?: number | null;
}

export interface ChatRequest {
  message: string;
  conversation_id?: string | null;
  approved_confirmation_id?: string | null;
  approved_high_value?: boolean;
}

export interface ToolTraceItem {
  tool: string;
  arguments: Record<string, unknown>;
  success: boolean;
  error?: string | null;
}

export interface ChatResponse {
  conversation_id: string;
  assistant_message: string;
  pending_confirmation_id: string | null;
  requires_additional_confirmation: boolean;
  tool_trace: ToolTraceItem[];
}

export interface CartItem {
  dish_id: string;
  dish_name: string;
  restaurant_id: string;
  quantity: number;
  unit_price: number;
  line_total: number;
}

export interface CartResponse {
  cart_id: string;
  user_id: string;
  items: CartItem[];
  item_count: number;
  subtotal: number;
  currency: string;
}

async function apiRequest<T>(
  path: string,
  token: string,
  method: "GET" | "POST" | "PATCH" | "DELETE" = "GET",
  body?: unknown
): Promise<T> {
  const headers: HeadersInit = {
    "Content-Type": "application/json",
    Authorization: `Bearer ${token}`,
  };

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers,
    ...(body !== undefined
      ? { body: JSON.stringify(body) }
      : {}),
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(
      `API request failed (${response.status}): ${errorText}`
    );
  }

  return response.json() as Promise<T>;
}

export async function createEvalToken(
  profile: EvalTokenProfile
): Promise<EvalTokenResponse> {
  const response = await fetch(`${API_BASE_URL}/api/eval/token`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(profile),
  });

  if (!response.ok) {
    throw new Error(`Token creation failed: ${response.status}`);
  }

  return response.json() as Promise<EvalTokenResponse>;
}

export function getCurrentUser(
  token: string
): Promise<UserProfile> {
  return apiRequest<UserProfile>("/api/auth/me", token);
}

export function sendChatMessage(
  token: string,
  chatRequest: ChatRequest
): Promise<ChatResponse> {
  return apiRequest<ChatResponse>(
    "/api/chat",
    token,
    "POST",
    chatRequest
  );
}

export function declineOrderApproval(
  token: string,
  conversationId: string,
  confirmationId: string
): Promise<ChatResponse> {
  return apiRequest<ChatResponse>(
    "/api/chat/decline",
    token,
    "POST",
    {
      conversation_id: conversationId,
      confirmation_id: confirmationId,
    }
  );
}

export function getCart(token: string): Promise<CartResponse> {
  return apiRequest<CartResponse>("/api/cart", token);
}

export function addCartItem(
  token: string,
  dishId: string,
  quantity = 1
): Promise<CartResponse> {
  return apiRequest<CartResponse>(
    "/api/cart/items",
    token,
    "POST",
    { dish_id: dishId, quantity }
  );
}

export function updateCartItem(
  token: string,
  dishId: string,
  quantity: number
): Promise<CartResponse> {
  return apiRequest<CartResponse>(
    `/api/cart/items/${encodeURIComponent(dishId)}`,
    token,
    "PATCH",
    { quantity }
  );
}

export function removeCartItem(
  token: string,
  dishId: string
): Promise<CartResponse> {
  return apiRequest<CartResponse>(
    `/api/cart/items/${encodeURIComponent(dishId)}`,
    token,
    "DELETE"
  );
}
