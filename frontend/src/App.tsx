
import { useEffect, useRef, useState } from 'react'
import './App.css'
import {
  createEvalToken,
  getCurrentUser,
  getCart,
  sendChatMessage,
  declineOrderApproval,
  updateCartItem,
  removeCartItem,
  type UserProfile,
  type CartResponse,
  type ToolTraceItem,
} from './api'

type Message = {
  id: number
  role: 'assistant' | 'user'
  content: string
  tools?: ToolTraceItem[]
}

type ConnectionResult = {
  token: string
  profile: UserProfile
}

function App() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 1,
      role: 'assistant',
      content:
        "Hey! I'm Twiggy Genie! I can help you discover restaurants, explore menus and order food. What are you craving today?",
    },
  ])

  const [input, setInput] = useState('')
  const [profile, setProfile] = useState<UserProfile | null>(null)
  const [cart, setCart] = useState<CartResponse | null>(null)

  const [connectionStatus, setConnectionStatus] = useState<
    'connecting' | 'connected' | 'error'
  >('connecting')

  const [sending, setSending] = useState(false)
  const [cartLoading, setCartLoading] = useState(false)

  const [conversationId, setConversationId] = useState<string | null>(null)
  const [pendingConfirmationId, setPendingConfirmationId] =
    useState<string | null>(null)
  const [requiresHighValueConfirmation, setRequiresHighValueConfirmation] =
    useState(false)

  const authTokenRef = useRef<string | null>(null)
  const connectionPromise = useRef<Promise<ConnectionResult> | null>(null)

  useEffect(() => {
    let active = true

    if (!connectionPromise.current) {
      connectionPromise.current = (async () => {
        const tokenResponse = await createEvalToken({
          diet: 'veg',
          allergens: ['peanut'],
          city: 'Hyderabad',
          budget: 500,
        })

        const userProfile = await getCurrentUser(tokenResponse.token)

        return {
          token: tokenResponse.token,
          profile: userProfile,
        }
      })()
    }

    connectionPromise.current
      .then(async (result) => {
        if (!active) return

        authTokenRef.current = result.token
        setProfile(result.profile)
        setConnectionStatus('connected')

        try {
          const cartData = await getCart(result.token)
          if (active) setCart(cartData)
        } catch (error) {
          console.error('Cart loading failed:', error)
        }
      })
      .catch((error: unknown) => {
        if (!active) return

        console.error('Twiggy Genie connection failed:', error)
        setConnectionStatus('error')
      })

    return () => {
      active = false
    }
  }, [])

  async function refreshCart() {
    const token = authTokenRef.current
    if (!token) return

    setCartLoading(true)

    try {
      const cartData = await getCart(token)
      setCart(cartData)
    } catch (error) {
      console.error('Cart refresh failed:', error)
    } finally {
      setCartLoading(false)
    }
  }

  async function handleSend(overrideMessage?: string) {
    const message = (overrideMessage ?? input).trim()
    const token = authTokenRef.current

    if (!message || !token || sending) return

    setInput('')
    setSending(true)

    setMessages((previous) => [
      ...previous,
      {
        id: Date.now(),
        role: 'user',
        content: message,
      },
    ])

    try {
      const response = await sendChatMessage(token, {
        message,
        conversation_id: conversationId,
      })

      setConversationId(response.conversation_id)

      setMessages((previous) => [
        ...previous,
        {
          id: Date.now() + 1,
          role: 'assistant',
          content: response.assistant_message,
          tools: response.tool_trace,
        },
      ])

      setPendingConfirmationId(response.pending_confirmation_id)
      setRequiresHighValueConfirmation(
        response.requires_additional_confirmation
      )

      await refreshCart()
    } catch (error) {
      console.error('Chat request failed:', error)

      setMessages((previous) => [
        ...previous,
        {
          id: Date.now() + 1,
          role: 'assistant',
          content:
            error instanceof Error
              ? `Sorry, I couldn't complete that request. ${error.message}`
              : 'Sorry, something went wrong while contacting Twiggy Genie.',
        },
      ])
    } finally {
      setSending(false)
    }
  }

  async function handleApproveOrder() {
    if (!pendingConfirmationId || !authTokenRef.current || sending) return

    const confirmationId = pendingConfirmationId
    const highValue = requiresHighValueConfirmation

    setPendingConfirmationId(null)
    setSending(true)

    const approvalMessage = highValue
      ? 'I explicitly confirm the order total above INR 2000. Please place the order.'
      : 'Yes, I approve this order. Please place it now.'

    setMessages((previous) => [
      ...previous,
      {
        id: Date.now(),
        role: 'user',
        content: highValue
          ? 'I confirm the high-value order.'
          : 'I approve this order.',
      },
    ])

    try {
      const response = await sendChatMessage(authTokenRef.current, {
        message: approvalMessage,
        conversation_id: conversationId,
        approved_confirmation_id: confirmationId,
        approved_high_value: highValue,
      })

      setConversationId(response.conversation_id)

      setMessages((previous) => [
        ...previous,
        {
          id: Date.now() + 1,
          role: 'assistant',
          content: response.assistant_message,
          tools: response.tool_trace,
        },
      ])

      setPendingConfirmationId(response.pending_confirmation_id)
      setRequiresHighValueConfirmation(
        response.requires_additional_confirmation
      )

      await refreshCart()
    } catch (error) {
      console.error('Order approval failed:', error)

      setMessages((previous) => [
        ...previous,
        {
          id: Date.now() + 1,
          role: 'assistant',
          content:
            error instanceof Error
              ? `Order approval failed: ${error.message}`
              : 'I could not complete the approval request.',
        },
      ])
    } finally {
      setSending(false)
    }
  }

  async function handleDeclineOrder() {
    const token = authTokenRef.current
    const confirmationId = pendingConfirmationId
    const currentConversationId = conversationId

    if (
      !token ||
      !confirmationId ||
      !currentConversationId ||
      sending
    ) {
      return
    }

    setSending(true)

    try {
      const response = await declineOrderApproval(
        token,
        currentConversationId,
        confirmationId
      )

      setPendingConfirmationId(response.pending_confirmation_id)
      setRequiresHighValueConfirmation(
        response.requires_additional_confirmation
      )

      setMessages((previous) => [
        ...previous,
        {
          id: Date.now(),
          role: 'assistant',
          content: response.assistant_message,
        },
      ])
    } catch (error) {
      console.error('Order decline failed:', error)

      setMessages((previous) => [
        ...previous,
        {
          id: Date.now() + 1,
          role: 'assistant',
          content:
            error instanceof Error
              ? `Could not decline the order preview: ${error.message}`
              : 'I could not decline the order preview. Please try again.',
        },
      ])
    } finally {
      setSending(false)
    }
  }

  async function handleQuantityChange(
    dishId: string,
    quantity: number
  ) {
    const token = authTokenRef.current
    if (!token || quantity < 1) return

    try {
      const updatedCart = await updateCartItem(token, dishId, quantity)
      setCart(updatedCart)
      setPendingConfirmationId(null)
    } catch (error) {
      console.error('Quantity update failed:', error)
      alert(error instanceof Error ? error.message : 'Could not update quantity.')
    }
  }

  async function handleRemoveItem(dishId: string) {
    const token = authTokenRef.current
    if (!token) return

    try {
      const updatedCart = await removeCartItem(token, dishId)
      setCart(updatedCart)
      setPendingConfirmationId(null)
    } catch (error) {
      console.error('Remove item failed:', error)
      alert(error instanceof Error ? error.message : 'Could not remove item.')
    }
  }

  function handleNewChat() {
    setMessages([
      {
        id: Date.now(),
        role: 'assistant',
        content: "Hey! I'm Twiggy Genie! What would you like to eat today?",
      },
    ])

    setConversationId(null)
    setPendingConfirmationId(null)
    setRequiresHighValueConfirmation(false)
    setInput('')
  }

  const dietLabel = profile
    ? profile.diet === 'veg'
      ? 'Vegetarian'
      : profile.diet.charAt(0).toUpperCase() + profile.diet.slice(1)
    : 'Loading profile...'

  const subtotal = Number(cart?.subtotal ?? 0)
  const deliveryFee = cart && cart.items.length > 0 ? 30 : 0
  const total = subtotal + deliveryFee

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">T</div>
          <div>
            <h1>twiggy</h1>
            <span>GENIE</span>
          </div>
        </div>

        <button className="new-chat-button" onClick={handleNewChat}>
          <span>+</span> New conversation
        </button>

        <div className="sidebar-section">
          <p className="sidebar-label">WORKSPACE</p>
          <div className="nav-item active">
            <span>✦</span> AI Assistant
          </div>
          <div className="nav-item">
            <span>◷</span> Order history
          </div>
          <div className="nav-item">
            <span>♡</span> Saved restaurants
          </div>
        </div>

        <div className="sidebar-bottom">
          <div className="profile">
            <div className="avatar">
              {profile?.name?.charAt(0).toUpperCase() || 'T'}
            </div>
            <div className="profile-info">
              <strong>{profile?.name || 'Connecting profile...'}</strong>
              <span>
                {profile
                  ? `${profile.city} · ${dietLabel}`
                  : connectionStatus === 'error'
                    ? 'Profile unavailable'
                    : 'Loading evaluation profile...'}
              </span>
            </div>
            <span className="profile-menu">···</span>
          </div>
        </div>
      </aside>

      <main className="chat-area">
        <header className="topbar">
          <div>
            <span className="mobile-brand">✦ Twiggy Genie</span>
            <p className="breadcrumb">
              Workspace / <strong>AI Assistant</strong>
            </p>
          </div>

          <div className="connection-status" aria-live="polite">
            <span className="status-dot"></span>
            {connectionStatus === 'connected'
              ? 'API connected'
              : connectionStatus === 'error'
                ? 'Connection failed'
                : 'Connecting to API...'}
          </div>
        </header>

        <section className="conversation">
          <div className="conversation-heading">
            <div className="heading-icon">✦</div>
            <h2>Your food, your way.</h2>
            <p>Tell me what you're craving. I'll take care of the search.</p>
          </div>

          <div className="messages">
            {messages.map((message) => (
              <div className={`message-row ${message.role}`} key={message.id}>
                {message.role === 'assistant' && (
                  <div className="message-avatar">T</div>
                )}

                <div className="message-content">
                  <span className="message-author">
                    {message.role === 'assistant' ? 'Twiggy Genie' : 'You'}
                  </span>

                  <div className="message-bubble">
                    {message.content}
                  </div>

                  {message.tools && message.tools.length > 0 && (
                    <div className="tool-trace">
                      <strong>Tool activity</strong>

                      {message.tools.map((tool, index) => (
                        <div className="tool-trace-item" key={`${tool.tool}-${index}`}>
                          <span>{tool.success ? '✓' : '✕'}</span>
                          <div>
                            <strong>{tool.tool}</strong>
                            <small>
                              {tool.success
                                ? 'Completed successfully'
                                : tool.error || 'Tool execution failed'}
                            </small>
                            <small className="tool-arguments">
                              Arguments: {JSON.stringify(tool.arguments)}
                            </small>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {sending && (
              <div className="message-row assistant">
                <div className="message-avatar">T</div>
                <div className="message-content">
                  <span className="message-author">Twiggy Genie</span>
                  <div className="message-bubble">Thinking...</div>
                </div>
              </div>
            )}
          </div>

          {pendingConfirmationId && (
            <div className="preview-notice">
              <strong>Order approval required</strong>
              <p>
                {requiresHighValueConfirmation
                  ? 'This order exceeds ₹2,000. Please explicitly confirm the high-value order before placing it.'
                  : 'Review the order preview in the conversation before approving.'}
              </p>
              <button
                onClick={handleApproveOrder}
                disabled={sending}
              >
                {requiresHighValueConfirmation
                  ? 'Confirm high-value order'
                  : 'Approve and place order'}
              </button>
              <button
                onClick={handleDeclineOrder}
                disabled={sending}
              >
                {sending ? 'Please wait...' : 'Not now'}
              </button>
            </div>
          )}

          <div className="suggestions">
            <span className="suggestion-label">TRY ASKING</span>
            {[
              'Find vegetarian food in Hyderabad',
              'Show me South Indian restaurants',
              'Find something under ₹300',
            ].map((suggestion) => (
              <button
                key={suggestion}
                className="suggestion-chip"
                onClick={() => setInput(suggestion)}
              >
                {suggestion} →
              </button>
            ))}
          </div>

          <div className="composer">
            <textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !event.shiftKey) {
                  event.preventDefault()
                  void handleSend()
                }
              }}
              placeholder="Ask Twiggy Genie anything about food..."
              rows={2}
              disabled={sending || connectionStatus !== 'connected'}
            />

            <div className="composer-footer">
              <span>Enter to send · Shift + Enter for a new line</span>
              <button
                className="send-button"
                onClick={() => void handleSend()}
                disabled={!input.trim() || sending || connectionStatus !== 'connected'}
                aria-label="Send message"
              >
                →
              </button>
            </div>
          </div>

          <p className="disclaimer">
            Twiggy Genie can make mistakes. Review your order before confirming.
          </p>
        </section>
      </main>

      <aside className="cart-panel">
        <div className="cart-header">
          <div>
            <span className="panel-eyebrow">YOUR ORDER · LIVE</span>
            <h2>
              My cart <span className="cart-count">{cart?.item_count ?? 0}</span>
            </h2>
          </div>
          <span className="cart-icon">▣</span>
        </div>

        <div className="cart-items">
          {cartLoading ? (
            <p>Refreshing cart...</p>
          ) : !cart || cart.items.length === 0 ? (
            <div className="empty-cart">
              <div className="dish-image">🛒</div>
              <strong>Your cart is empty</strong>
              <p>Ask Twiggy Genie to find something delicious.</p>
            </div>
          ) : (
            cart.items.map((item) => (
              <div className="cart-item" key={item.dish_id}>
                <div className="dish-image">🍽</div>

                <div className="dish-details">
                  <strong>{item.dish_name}</strong>
                  <span>{item.restaurant_id} · {item.dish_id}</span>
                  <strong className="dish-price">
                    ₹{Number(item.line_total).toFixed(2)}
                  </strong>

                  <div className="quantity-buttons">
                    <button
                      onClick={() => {
                        if (item.quantity > 1) {
                          void handleQuantityChange(item.dish_id, item.quantity - 1)
                        } else {
                          void handleRemoveItem(item.dish_id)
                        }
                      }}
                      aria-label="Decrease quantity"
                    >
                      −
                    </button>

                    <strong>{item.quantity}</strong>

                    <button
                      onClick={() => void handleQuantityChange(item.dish_id, item.quantity + 1)}
                      aria-label="Increase quantity"
                    >
                      +
                    </button>
                  </div>

                  <button
                    className="remove-cart-item"
                    onClick={() => void handleRemoveItem(item.dish_id)}
                  >
                    Remove
                  </button>
                </div>
              </div>
            ))
          )}
        </div>

        <div className="delivery-address">
          <span className="address-icon">⌖</span>
          <div>
            <span>DELIVERING TO</span>
            <strong>{profile?.address || profile?.city || 'Loading...'}</strong>
            <small>
              {profile?.address
                ? 'Evaluation profile address'
                : 'No saved delivery address'}
            </small>
          </div>
        </div>

        <div className="bill">
          <h3>Bill details</h3>
          <div>
            <span>Subtotal</span>
            <span>₹{subtotal.toFixed(2)}</span>
          </div>
          <div>
            <span>Delivery fee</span>
            <span>₹{deliveryFee.toFixed(2)}</span>
          </div>
          <div className="bill-total">
            <strong>Total</strong>
            <strong>₹{total.toFixed(2)}</strong>
          </div>
        </div>

        <button
          className="checkout-button"
          onClick={() => void handleSend('Please preview my current cart and show me the final order total.')}
          disabled={!cart || cart.items.length === 0 || sending}
        >
          Preview order <span>→</span>
        </button>

        <div className="cart-security">
          <span>🔒</span>
          Orders require your explicit approval.
        </div>
      </aside>
    </div>
  )
}

export default App
