# Kiến trúc và mô hình

~~~mermaid
flowchart LR
  Browser --> Next[Next.js và NextAuth]
  Browser --> DRF[Django REST Framework]
  Next --> DRF
  Next --> DB[(MySQL)]
  DRF --> DB
  DRF --> Blob[Local hoặc Azure Blob]
  DRF --> SePay
  SePay --> DRF
  Worker[OutboxWorker] --> DB
  Worker --> SMTP
~~~

~~~mermaid
erDiagram
  USER o|--o{ CUSTOMER_ORDER : owns
  USER o|--o{ MESSAGE : receives
  CATALOG_ENTRY ||--o{ PRODUCT : classifies
  PRODUCT ||--o{ PRODUCT_VARIANT : has
  CUSTOMER_ORDER ||--o{ CUSTOMER_ORDER_PRODUCT : contains
  PRODUCT ||--o{ CUSTOMER_ORDER_PRODUCT : snapshots
  PRODUCT_VARIANT o|--o{ CUSTOMER_ORDER_PRODUCT : identifies
  CUSTOMER_ORDER ||--o{ PAYMENT : reconciles
  OPERATION {
    string id PK
    string kind
    json data
  }
  DJANGO_MIGRATIONS {
    bigint id PK
    string app
    string name
  }
~~~

~~~mermaid
classDiagram
  class HeaderAuthentication
  class JwtAuthentication
  class IsAdminKey
  class IsInternalUser
  class Principal
  HeaderAuthentication --> Principal
  JwtAuthentication --> Principal
  IsAdminKey --> Principal
  IsInternalUser --> Principal
  class OrderService
  class StockService
  class EmailOutboxService
  OrderService --> StockService
  OrderService --> EmailOutboxService
  class PaymentProvider
  class CodProvider
  class SepayProvider
  PaymentProvider <|-- CodProvider
  PaymentProvider <|-- SepayProvider
  class PaymentService
  PaymentService --> EmailOutboxService
  class OutboxWorker
  OutboxWorker --> Message
  EmailOutboxService --> Message
  class StorageBackend
  class LocalStorage
  class AzureBlobStorage
  StorageBackend <|-- LocalStorage
  StorageBackend <|-- AzureBlobStorage
~~~
