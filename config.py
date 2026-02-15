from pymongo import MongoClient

client_bot = MongoClient("mongodb://localhost:27017")

db_GBPaySubscription_order = client_bot.test_db.order
db_GBPaySubscription_order_microservice = client_bot.test_db.order_microservice
db_GBPaySubscription_merchant = client_bot.test_db.merchant
db_GBPaySubscription_merchant_eu = client_bot.test_db.merchant_eu
db_GBPaySubscription_merchant_mir = client_bot.test_db.merchant_mir
