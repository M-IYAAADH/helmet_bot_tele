📘 FULL PROJECT PROMPT — Helmet Inventory, Sales, Banking & AI Telegram Bot

Build a complete production-grade system with the following requirements:

1️⃣ System Summary

Create a Telegram bot connected to a Django REST Framework backend with a PostgreSQL database.

The system manages:

Helmet inventory

Orders from Temu

Stock movements

Sales & profit

Bank/cash balance

AI-powered insights

Automatic SKU generation

Status workflow (ORDERED → RECEIVED → IN STOCK → SOLD)

Quick, clean, card-style UI with buttons

A “main transaction list” used by an external reporting website

Everything must work with minimal typing, mostly buttons.

2️⃣ Product Catalog (standardized)

Map all helmet types to these official product definitions:

Product	Prefix	Product ID
Matte Black	BLK-MT	P001
Jet Black	BLK-JT	P002
Carbon Fiber	CBN-FB	P003
Blue Big	BLU-BG	P004
Blue V2	BLU-V2	P005
Pink (includes Purple Helmet)	PNK-ST	P006

All past helmets = Medium size, code M.

3️⃣ SKU Generation Rules

SKU format:

PREFIX-SIZE-SERIAL


Example:

BLK-MT-M-001


Rules:

Each product+size has its own serial sequence

Serial starts from 001 per product type

Serial increments for each unit

Stored in sku_sequences table

Bot always generates next SKU using the sequence

For existing data, sequences finish here:

Group	Last Serial
BLK-MT-M	017
BLK-JT-M	005
CBN-FB-M	003
BLU-BG-M	004
BLU-V2-M	001
PNK-ST-M	003

The next added items continue from these serials.

4️⃣ Inventory Status Workflow

Every batch moves through these states:

ORDERED 
   ↓
RECEIVED 
   ↓
IN STOCK 
   ↓
SOLD


ORDERED
Item was purchased but has not arrived.

RECEIVED
Box arrived, SKUs generated, waiting for confirmation.

IN STOCK
Item ready to sell (available in inventory).

SOLD
All units sold.

5️⃣ Bot Features
🔹 Inventory Section

View active stock

View ordered items

Add stock

Update batch status (ORDERED → RECEIVED → IN STOCK)

View batches

Low stock alerts

Print labels for helmets

When stock is added:

Select product (buttons)

Select size (S/M/L/XL)

Bot generates SKUs (according to sequence)

User inputs quantity + unit cost

Bot creates Batch + Unit SKUs + Transaction entries

🔹 Sales Section

Add sale

Choose product → choose batch → enter qty → price → payment method

Auto:

Calculate profit

Deduct SKUs from inventory

Update cash/bank

Create SALE transaction

Prevent selling unavailable items

View:

Today’s sales

Month sales

Profit summary

🔹 Bank/Cash Section

Add expenses

Add other income

Auto-update balances

View:

Cash

Bank

Total balance

Cash flow

🔹 AI Assistant

Using OpenAI:

Answer natural questions (“How many Matte Black do I have?”)

Generate pricing suggestions

Produce Dhivehi/English marketing captions

Summaries:

“Daily Sales Summary”

“Weekly Report”

“Stock running low warnings”

6️⃣ Database Structure
products

product_id

name

prefix

default_size

sku_sequences

group (e.g., BLK-MT-M)

last_serial

batches

order_id

product_id

quantity

unit_price

status (ORDERED / RECEIVED / IN_STOCK / SOLD)

delivery_name

timestamps

helmet_items (physical SKUs)

sku

product_id

serial_number

size

batch_id

unit_cost

status

sales

sale_id

sku

product_id

batch_id

cost

sale_price

profit

date/time

payment_method

accounts (Cash, Bank, etc.)

account_id

name

balance

main_transactions (the “master list” used for reporting site)

Contains every stock movement:

id

type (STOCK_IN / SALE / EXPENSE / INCOME)

product_id

sku (optional)

order_id

qty_in

qty_out

cost

sale_price

profit

account

date/time

note

7️⃣ Order Status Update Feature — IMPORTANT

Bot must provide a dedicated screen:

ORDERED ITEMS

Shows cards:

QTY | PRODUCT | ORDER ID
 3  | Jet Black | 2025_17
Status: ORDERED (Sharoou)

[Mark RECEIVED] [Back]


When pressed:

Status becomes RECEIVED

SKUs generated

Bot shows them

Next button: Move to IN STOCK

8️⃣ Card UI Style

Use clean 2-row card format:

Row 1: Label1 | Label2 | Label3
Row 2: Value1 | Value2 | Value3

Example (inventory item):

QTY | Product | Code
 2  | Matte Black | BLK-MT-M
Status: SOLD


Example (sales record):

QTY | Product | Batch
 1  | Jet Black | 2025_11

Cost | Sale | Profit
587.65 | 1125 | 537.34

9️⃣ Reporting Integration

Create external reporting website with:

Read-only access to main_transactions

Filter by:

Date range

Product

SKU

Payment method

Profit

Order ID

Export to CSV/Excel

Charts for:

Sales

Profit

Stock movement

Product performance

🔟 Bot Requirements Summary

95% button-based

Compact card UI

Auto codes, auto dates, auto SKUs

Error protection (can’t sell > stock)

Must handle multiple admins

Must show clean dashboards

Every event goes into main_transactions