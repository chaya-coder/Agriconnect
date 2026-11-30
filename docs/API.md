# API reference

Interactive docs: **http://localhost:8000/docs** (Swagger UI). Machine-readable schema: `docs/openapi.json` (generated from the running app).

Auth: `Authorization: Bearer <JWT>` from `/api/auth/otp/verify` (farmers) or `/api/auth/login` (buyers, companies, admin). Roles: farmer, buyer, company, admin. Money is NUMERIC(14,2); prices are per quintal, quantities in kg.

## admin
| Method | Path | Summary |
|---|---|---|
| GET | `/api/admin/audit` | Audit Log |
| GET | `/api/admin/bids` | Bids |
| POST | `/api/admin/bids/{bid_id}/void` | Void Bid |
| GET | `/api/admin/listings` | Listings |
| POST | `/api/admin/listings/{lid}/cancel` | Cancel Listing |
| POST | `/api/admin/listings/{lid}/hide` | Hide |
| POST | `/api/admin/listings/{lid}/unhide` | Unhide |
| GET | `/api/admin/settings` | Get Settings |
| POST | `/api/admin/settings` | Set Setting |
| GET | `/api/admin/stats` | Stats |
| GET | `/api/admin/transactions` | Txns |
| POST | `/api/admin/transactions/{tid}/cancel` | Cancel Txn |
| GET | `/api/admin/users` | Users |
| POST | `/api/admin/users/{uid}/suspend` | Suspend |
| POST | `/api/admin/users/{uid}/unsuspend` | Unsuspend |
| POST | `/api/admin/users/{uid}/verify` | Verify |

## agent
| Method | Path | Summary |
|---|---|---|
| POST | `/api/agent/chat` | Chat |
| POST | `/api/agent/confirm` | Confirm |

## analytics
| Method | Path | Summary |
|---|---|---|
| GET | `/api/analytics/admin` | Admin |
| GET | `/api/analytics/buyer` | Buyer |
| GET | `/api/analytics/company` | Company |
| GET | `/api/analytics/farmer` | Farmer |

## auth
| Method | Path | Summary |
|---|---|---|
| POST | `/api/auth/buyer/register` | Buyer Register |
| POST | `/api/auth/company/register` | Company Register |
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/otp/request` | Otp Request |
| POST | `/api/auth/otp/verify` | Otp Verify |

## bids
| Method | Path | Summary |
|---|---|---|
| POST | `/api/bids/{bid_id}/accept` | Accept |
| POST | `/api/bids/{bid_id}/reject` | Reject |

## company
| Method | Path | Summary |
|---|---|---|
| GET | `/api/company/dashboard` | Company Dash |
| POST | `/api/company/offers` | Add Offer |
| POST | `/api/company/offers/{oid}/toggle` | Toggle Offer |
| POST | `/api/company/orders/{oid}/status` | Set Order Status |
| POST | `/api/company/products` | Add Product |

## dev
| Method | Path | Summary |
|---|---|---|
| POST | `/api/dev/reset` | Dev Reset |

## health
| Method | Path | Summary |
|---|---|---|
| GET | `/api/health` | Health |

## listings
| Method | Path | Summary |
|---|---|---|
| GET | `/api/listings` | Search Listings |
| POST | `/api/listings` | Create Listing |
| GET | `/api/listings/{lid}` | Get Listing |
| GET | `/api/listings/{lid}/bids` | List Bids |
| POST | `/api/listings/{lid}/bids` | Place Bid |
| GET | `/api/listings/{lid}/book` | Book |
| POST | `/api/listings/{lid}/cancel` | Cancel Listing |
| GET | `/api/listings/{lid}/chat` | Get Chat |
| POST | `/api/listings/{lid}/chat` | Send Chat |
| GET | `/api/listings/{lid}/chat/threads` | Chat Threads |
| GET | `/api/listings/{lid}/fairdeal` | Fairdeal |
| POST | `/api/listings/{lid}/publish` | Publish |
| POST | `/api/listings/{lid}/relist` | Relist |

## market
| Method | Path | Summary |
|---|---|---|
| GET | `/api/market/crops` | Crops |
| GET | `/api/market/demand` | Demand |
| GET | `/api/market/forecast` | Forecast |
| GET | `/api/market/history` | History |
| GET | `/api/market/prices` | Prices |
| GET | `/api/market/recommend` | Recommend |

## me
| Method | Path | Summary |
|---|---|---|
| GET | `/api/me` | Me |
| PATCH | `/api/me` | Update Me |

## notifications
| Method | Path | Summary |
|---|---|---|
| GET | `/api/notifications` | Notifications |
| POST | `/api/notifications/read` | Mark Read |

## rewards
| Method | Path | Summary |
|---|---|---|
| GET | `/api/rewards` | Rewards |

## store
| Method | Path | Summary |
|---|---|---|
| GET | `/api/store/compare` | Compare |
| GET | `/api/store/orders` | My Orders |
| POST | `/api/store/orders` | Place Order |
| POST | `/api/store/orders/{oid}/cancel` | Cancel Order |
| GET | `/api/store/products` | Products |
| GET | `/api/store/quote` | Get Quote |
| GET | `/api/store/recommend` | Recommend |

## transactions
| Method | Path | Summary |
|---|---|---|
| GET | `/api/transactions` | My Transactions |
| GET | `/api/transactions/{tid}` | Get Txn |
| POST | `/api/transactions/{tid}/cancel` | Cancel Txn |
| POST | `/api/transactions/{tid}/complete` | Complete Txn |
| POST | `/api/transactions/{tid}/dispatch` | Dispatch Txn |
| POST | `/api/transactions/{tid}/pay` | Pay Txn |

## tts
| Method | Path | Summary |
|---|---|---|
| POST | `/api/tts` | Speak |
| GET | `/api/tts/languages` | Languages |

## uploads
| Method | Path | Summary |
|---|---|---|
| POST | `/api/uploads` | Upload |

## wallet
| Method | Path | Summary |
|---|---|---|
| GET | `/api/wallet` | Wallet |
| POST | `/api/wallet/callback` | Callback |
| GET | `/api/wallet/receipt/{ref}` | Receipt |
| POST | `/api/wallet/sandbox/pay/{intent_id}` | Sandbox Pay |
| POST | `/api/wallet/topup` | Create Topup |
