# Stock Radar

## What It Is

A static web dashboard for supermarket inventory analysis. Three synthetic CSV sources (products, sales 2025-2026, inventory) are joined by `product_id` by a Python batch script, which calculates the metrics and writes a `data.json` file. The web page reads that file and shows the manager which products have no movement, which are about to run out, and how much capital is tied up in excess inventory, with a clear recommendation for each product.

## Target Audience

Managers and inventory decision-makers of large supermarkets who need to decide what to buy, what to promote, and what to return to the supplier, without digging through thousands of rows of sales data.

## Problem It Solves

Sales, inventory, and product data live in separate places, so answering a simple question takes days. This leads to money tied up in products that do not sell, and to stockouts of products that do.

## Single Business Question

"Which products are not selling, how much capital is tied up in inventory, and what should the manager do?"

## Key Objectives

- Combine 3 data sources and turn them into clear findings
- Classify every product as: no sales, stockout risk, overstock, or healthy
- Compare sales 2025 vs 2026 and flag products whose sales dropped sharply
- Quantify tied-up capital and the suggested purchase quantity
- Give one clear, plain-language recommendation per product
- Keep the architecture static, simple, and under ~$2 per month

## Main User Flow

The manager opens the public URL (no login) and:
1. Sees summary cards (no sales, stockout risk, overstock, tied-up capital)
2. Reviews a table sorted by priority, with a status color for each product
3. Filters by category or status
4. Clicks a product to see its recommendation and its 2025 vs 2026 sales chart

## Scope

- In scope: dashboard, metrics, recommendations, synthetic data, bilingual README
- Out of scope for the MVP (future work): login with Amazon Cognito, S3 + AWS Glue + Amazon Athena data layer, Amazon QuickSight, real data (Corporación Favorita on Kaggle), AWS cost chart

## Project Context

- Solo hackathon project: "AWS desde Cero" (Código Facilito + AWS), challenge 2: Data Intelligence
- Build window: Saturday and Sunday. Monday: documented repository and demo video
- Deadline: December 14, 2026, 23:59 (UTC-6). 
- Must be a functional web app on a public AWS URL, using at least one AWS service
- All data is synthetic test data. No real people, customers, or companies
- Public GitHub repository with a bilingual README (Spanish first, then English)
- Code in English, user interface in Spanish