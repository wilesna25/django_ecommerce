# Session Management and Logout - Visual Diagrams

## Diagram 1: Complete Logout Flow

```mermaid
sequenceDiagram
    participant User
    participant Browser
    participant Django
    participant Database
    participant SessionStore

    User->>Browser: Click "Sign Out"
    Browser->>Django: POST /accounts/logout/
    Django->>Django: Store session_key
    Django->>Django: django_logout(request)
    Note over Django: Clear _auth_user_id
    Django->>SessionStore: flush()
    SessionStore->>Database: DELETE session
    Database-->>SessionStore: Session deleted
    SessionStore-->>Django: Session flushed
    Django->>SessionStore: create()
    SessionStore->>Database: INSERT new session
    Database-->>SessionStore: New session created
    SessionStore-->>Django: New session_key
    Django->>Django: Cleanup cart data
    Django->>Browser: Redirect to /
    Browser->>User: Show home page
```

## Diagram 2: Session State Transitions

```mermaid
stateDiagram-v2
    [*] --> NoSession: Initial State
    NoSession --> ActiveSession: User Login
    ActiveSession --> ActiveSession: User Activity
    Note right of ActiveSession
        Contains:
        - _auth_user_id
        - Custom data
        - Language pref
        - Cart session_key
    end note
    ActiveSession --> SessionFlushed: User Logout
    SessionFlushed --> NewEmptySession: Create New Session
    NewEmptySession --> ActiveSession: User Login Again
    NewEmptySession --> [*]: Session Expires
```

## Diagram 3: Problem vs Solution Comparison

```mermaid
graph TB
    subgraph "BEFORE FIX - Problem"
        A1[User Logs In] --> B1[Session Created]
        B1 --> C1[User Activity]
        C1 --> D1[User Logs Out]
        D1 --> E1[django_logout only]
        E1 --> F1[Session Data Remains]
        F1 --> G1[Browser Back Button]
        G1 --> H1[Session Data Still Accessible]
        H1 --> I1[SECURITY ISSUE!]
    end
    
    subgraph "AFTER FIX - Solution"
        A2[User Logs In] --> B2[Session Created]
        B2 --> C2[User Activity]
        C2 --> D2[User Logs Out]
        D2 --> E2[django_logout + flush + create]
        E2 --> F2[Session Completely Cleared]
        F2 --> G2[Browser Back Button]
        G2 --> H2[New Empty Session]
        H2 --> I2[Redirect to Login]
        I2 --> J2[SECURE!]
    end
```

## Diagram 4: Session Fixation Attack Prevention

```mermaid
sequenceDiagram
    participant Attacker
    participant User
    participant Django
    participant Database

    Note over Attacker: ATTACK SCENARIO (Without Fix)
    Attacker->>Django: Create session (key: abc123)
    Attacker->>User: Trick user to use session
    User->>Django: Login with session abc123
    Django->>Database: Store auth in session abc123
    Attacker->>Django: Use session abc123
    Django->>Attacker: Access granted (ATTACK SUCCESS!)
    
    Note over User: OUR SOLUTION
    User->>Django: Login with session abc123
    Django->>Database: Store auth in session abc123
    User->>Django: Logout
    Django->>Database: DELETE session abc123
    Django->>Django: Create new session xyz789
    Attacker->>Django: Try to use session abc123
    Django->>Attacker: Session not found (ATTACK FAILED!)
```

## Diagram 5: Browser Back Button Behavior

```mermaid
sequenceDiagram
    participant User
    participant Browser
    participant Cache
    participant Django
    participant Middleware

    User->>Browser: Login & Access Profile
    Browser->>Django: GET /accounts/profile/
    Django->>Browser: 200 OK (Profile Page)
    Browser->>Cache: Store page in cache
    
    User->>Browser: Click Logout
    Browser->>Django: POST /accounts/logout/
    Django->>Django: Flush session
    Django->>Browser: Redirect to /
    
    User->>Browser: Click Back Button
    Browser->>Cache: Retrieve cached page
    Cache->>Browser: Show cached profile page
    Browser->>Django: Request for profile data
    Django->>Middleware: Check authentication
    Middleware->>Django: User not authenticated
    Django->>Browser: 302 Redirect to /accounts/login/
    Browser->>User: Show login page (SECURE!)
```

## Diagram 6: Session Data Lifecycle

```mermaid
graph LR
    A[Session Created] --> B[Data Added]
    B --> C[User Activity]
    C --> D{User Action}
    D -->|Continue| C
    D -->|Logout| E[Session Flushed]
    E --> F[Data Deleted]
    F --> G[New Session Created]
    G --> A
    
    style E fill:#ff9999
    style F fill:#ff9999
    style G fill:#99ff99
```

## Diagram 7: Component Interaction

```mermaid
graph TB
    subgraph "Logout View"
        A[logout_view]
    end
    
    subgraph "Django Auth"
        B[django_logout]
    end
    
    subgraph "Session Management"
        C[session.flush]
        D[session.create]
    end
    
    subgraph "Data Cleanup"
        E[Cart Cleanup]
    end
    
    subgraph "Database"
        F[(Session Table)]
        G[(Cart Table)]
    end
    
    A --> B
    A --> C
    A --> D
    A --> E
    B --> F
    C --> F
    D --> F
    E --> G
    
    style A fill:#4a90e2
    style B fill:#f5a623
    style C fill:#d0021b
    style D fill:#7ed321
    style E fill:#9013fe
```

## Diagram 8: Security Layers

```mermaid
graph TD
    A[User Request] --> B{Authentication Check}
    B -->|Not Authenticated| C[Middleware Redirect]
    B -->|Authenticated| D{Session Valid?}
    D -->|No| C
    D -->|Yes| E[Process Request]
    
    F[Logout Request] --> G[Clear Authentication]
    G --> H[Flush Session]
    H --> I[Delete Session from DB]
    I --> J[Create New Session]
    J --> K[Cleanup Related Data]
    K --> L[Redirect to Home]
    
    style H fill:#d0021b
    style I fill:#d0021b
    style J fill:#7ed321
```

## Diagram 9: Test Coverage Map

```mermaid
graph TB
    A[Logout Tests] --> B[Unit Tests]
    A --> C[Integration Tests]
    A --> D[E2E Tests]
    
    B --> B1[Session Clearing]
    B --> B2[Authentication State]
    B --> B3[Session Key Regeneration]
    B --> B4[Message Display]
    
    C --> C1[Session Persistence]
    C --> C2[Cart Cleanup]
    C --> C3[Language Preference]
    C --> C4[Multiple Variables]
    
    D --> D1[Complete Workflow]
    D --> D2[Browser Back Button]
    D --> D3[Cross-User Isolation]
    D --> D4[Session Fixation]
    
    style A fill:#4a90e2
    style B fill:#7ed321
    style C fill:#f5a623
    style D fill:#9013fe
```

## Diagram 10: Data Flow on Logout

```mermaid
flowchart TD
    Start([User Clicks Logout]) --> Store[Store session_key]
    Store --> Logout[django_logout]
    Logout --> Flush[session.flush]
    Flush --> DeleteDB[(Delete from Database)]
    DeleteDB --> Create[session.create]
    Create --> InsertDB[(Insert New Session)]
    InsertDB --> Cleanup[Cleanup Cart Data]
    Cleanup --> DeleteCart[(Delete Session Carts)]
    DeleteCart --> Message[Show Success Message]
    Message --> Redirect[Redirect to Home]
    Redirect --> End([User Logged Out])
    
    style Flush fill:#d0021b
    style DeleteDB fill:#d0021b
    style Create fill:#7ed321
    style InsertDB fill:#7ed321
```

## Diagram 11: Before vs After Comparison

```mermaid
graph LR
    subgraph "BEFORE"
        A1[Login] --> B1[Session: abc123]
        B1 --> C1[Logout]
        C1 --> D1[Session: abc123<br/>Data: Still Present]
        D1 --> E1[Back Button]
        E1 --> F1[Data Accessible]
    end
    
    subgraph "AFTER"
        A2[Login] --> B2[Session: abc123]
        B2 --> C2[Logout]
        C2 --> D2[Session: abc123<br/>DELETED]
        D2 --> E2[New Session: xyz789]
        E2 --> F2[Back Button]
        F2 --> G2[Redirect to Login]
    end
    
    style D1 fill:#ff9999
    style F1 fill:#ff9999
    style D2 fill:#99ff99
    style E2 fill:#99ff99
    style G2 fill:#99ff99
```

## Diagram 12: Session Cookie Lifecycle

```mermaid
sequenceDiagram
    participant Browser
    participant Django
    participant Database

    Note over Browser,Database: Login Process
    Browser->>Django: POST /accounts/login/
    Django->>Database: Create session
    Database-->>Django: session_key: abc123
    Django->>Browser: Set-Cookie: sessionid=abc123
    
    Note over Browser,Database: Active Session
    Browser->>Django: Request with Cookie: sessionid=abc123
    Django->>Database: Load session abc123
    Database-->>Django: Session data
    Django->>Browser: Response
    
    Note over Browser,Database: Logout Process
    Browser->>Django: POST /accounts/logout/
    Django->>Database: DELETE session abc123
    Django->>Database: CREATE session xyz789
    Database-->>Django: session_key: xyz789
    Django->>Browser: Set-Cookie: sessionid=xyz789
    Note over Browser: Old cookie abc123 is now invalid
```

## Usage Instructions

These diagrams can be viewed in:
- GitHub (renders Mermaid automatically)
- VS Code (with Mermaid extension)
- Online Mermaid Editor: https://mermaid.live/
- Documentation tools that support Mermaid

## Key Takeaways from Diagrams

1. **Complete Flow**: Logout involves multiple steps, not just authentication clearing
2. **Session State**: Sessions transition through clear states
3. **Security**: Session fixation is prevented by creating new sessions
4. **Browser Behavior**: Back button is handled securely through middleware
5. **Data Lifecycle**: All session data is properly cleaned up
6. **Component Interaction**: Multiple components work together
7. **Security Layers**: Multiple layers protect against attacks
8. **Test Coverage**: Comprehensive testing ensures reliability
9. **Data Flow**: Clear flow from logout to cleanup
10. **Before/After**: Clear improvement in security

