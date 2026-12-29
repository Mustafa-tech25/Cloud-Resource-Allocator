"""Demo data for the CSC203 Compute PAYG OS project.

Every service is Pay-As-You-Go: there are no subscriptions or fixed packs.
A booking is quoted from the RATE_CARD, the money is reserved (escrow / credit
hold), and the client is finally billed only for the 2-hour slices actually used.
"""
RESOURCES = ["GPU Node (A100)", "CPU Node (16-core)", "High-RAM Node (128 GB)"]
RESOURCE_SHORT = ["GPU", "CPU", "RAM"]
TOTAL_RESOURCES = [6, 4, 3]

# PAYG rate card: PKR per node-hour (before tier / urgent surge).
RATE_CARD = {"GPU Node (A100)": 1500, "CPU Node (16-core)": 1000, "High-RAM Node (128 GB)": 1200}

# Initial Available = [1, 2, 2]; safe sequence = P1 -> P0 -> P3 -> P2.
ALLOCATIONS = [[1,0,0], [1,1,0], [2,0,1], [1,1,0]]
MAX_NEEDS = [[3,2,1], [2,2,1], [6,2,2], [2,2,1]]

WORKDAY_HOURS = 8
TIME_SLICE_HOURS = 2          # billing + scheduling quantum
MIN_BOOKING_HOURS = 2
MAX_JOBS_PER_NODE_PER_DAY = 3
SURGE_MULTIPLIER = 1.25       # rush tier, or any urgent request

COMPANIES = [
 {"id":"P0","name":"NexaTech Solutions","industry":"Software House","plan":"PAYG Standard (prepaid wallet)",
  "billing":"Prepaid","wallet":50000,"surge":1.0,"priority":3,"wait_cycles":0},
 {"id":"P1","name":"Indus Logistics Co.","industry":"Supply Chain","plan":"PAYG Auto-Top-Up Wallet",
  "billing":"Prepaid","wallet":8000,"surge":1.0,"priority":4,"wait_cycles":3,
  "auto_topup":True,"topup_amount":10000,"topup_limit":30000},
 {"id":"P2","name":"UrbanCart Retail","industry":"E-Commerce Flash Sale","plan":"PAYG Rush Tier (+25% surge)",
  "billing":"Prepaid","wallet":30000,"surge":SURGE_MULTIPLIER,"priority":1,"wait_cycles":1},
 {"id":"P3","name":"Crescent Builders","industry":"Construction & CAD","plan":"PAYG Metered (post-billed, credit limit)",
  "billing":"Post-paid","wallet":0,"surge":1.0,"priority":2,"wait_cycles":0,"credit_limit":20000},
]
# rate = RATE_CARD[skill] * surge ; estimated_cost = rate * hours (price locked at quote time)
INITIAL_REQUESTS = [
 {"request_id":"REQ-1001","process":"P0","company":"NexaTech Solutions","skill":"CPU Node (16-core)","hours":4,"priority":3,"wait_cycles":0,"status":"Pending","arrival_order":1,"urgent":False,"rate":1000,"estimated_cost":4000,"hours_used":0},
 {"request_id":"REQ-1002","process":"P1","company":"Indus Logistics Co.","skill":"High-RAM Node (128 GB)","hours":2,"priority":4,"wait_cycles":3,"status":"Pending","arrival_order":2,"urgent":False,"rate":1200,"estimated_cost":2400,"hours_used":0},
 {"request_id":"REQ-1003","process":"P2","company":"UrbanCart Retail","skill":"GPU Node (A100)","hours":2,"priority":1,"wait_cycles":1,"status":"Pending","arrival_order":3,"urgent":False,"rate":1875,"estimated_cost":3750,"hours_used":0},
 {"request_id":"REQ-1004","process":"P3","company":"Crescent Builders","skill":"CPU Node (16-core)","hours":6,"priority":2,"wait_cycles":0,"status":"Pending","arrival_order":4,"urgent":False,"rate":1000,"estimated_cost":6000,"hours_used":0},
]
