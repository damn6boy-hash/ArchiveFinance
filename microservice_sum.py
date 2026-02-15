from datetime import datetime, timedelta, timezone
from timeloop import Timeloop
from config import *
from collections import defaultdict
import pytz

tl = Timeloop()

def get_commision():

    commision = {}

    for project_db in db_GBPaySubscription_merchant.find({}):
        commision[project_db['signature']] = {
                                                "commision":float(project_db['commission'] if 'commission' in project_db else 0), 
                                                "eu_com":float(project_db['eu_com'] if 'eu_com' in project_db else 0),
                                                "method":"СПБ"
                                            }

    for project_db_eu in db_GBPaySubscription_merchant_eu.find({}):
        commision[project_db_eu['signature']] = {
                                                    "commision":float(project_db_eu['commission'] if 'commission' in project_db_eu else 0),
                                                    "eu_com":float(project_db_eu['eu_com'] if 'eu_com' in project_db_eu else 0), 
                                                    "method":"Visa/Mc"
                                                }

    for project_db_mir in db_GBPaySubscription_merchant_mir.find({}):
        commision[project_db_mir['signature']] = {
                                                    "commision":float(project_db_mir['commission'] if 'commission' in project_db_mir else 0),
                                                    "eu_com":float(project_db_mir['eu_com'] if 'eu_com' in project_db_mir else 0),
                                                    "method":"МИР"
                                                }

    return commision

@tl.job(interval=timedelta(days=1))
async def archive_expired_orders():

    order = list(db_GBPaySubscription_order.aggregate([
                                                    { '$match': { 'stage': 100 }},
                                                    { '$sort': {'datetime': -1} },
                                                  ]))
    

    
    commision = get_commision()
    dict_sum = {}
    for tr in order:

        dt_msk = datetime.fromtimestamp(tr["datetime"], tz=timezone.utc)

        if 'commision' in tr:
            if tr['commision'] != None and tr['commision'] != "":
                com_doc = tr['commision']
            else:
                com_doc = commision[tr['user_id']]['commision'] if tr['user_id'] in commision else 0
        else:
            com_doc = commision[tr['user_id']]['commision'] if tr['user_id'] in commision else 0
      
        label = dt_msk.strftime("%Y-%m-%d")
        user_id = tr.get("user_id", "")
        currency = tr.get("currency", "RUB")
        
        if label not in dict_sum:
            dict_sum[label] = {}
        if user_id not in dict_sum[label]:
            dict_sum[label][user_id] = {}
        if currency not in dict_sum[label][user_id]:
            dict_sum[label][user_id][currency] = {}
        if "turnover" not in dict_sum[label][user_id][currency]:
            dict_sum[label][user_id][currency]["turnover"] = 0
            dict_sum[label][user_id][currency]["margin"] = 0
            dict_sum[label][user_id][currency]["transactions"] = 0
        
        dict_sum[label][user_id][currency]["turnover"] += float(tr.get("amount", 0))
        dict_sum[label][user_id][currency]["margin"] += float(tr.get("amount", 0))*((100-float(com_doc))/100)
        dict_sum[label][user_id][currency]["transactions"] += 1

    date_archivated = datetime.now(timezone.utc)
    batch = []
    BATCH_SIZE = 1000
    for label in dict_sum:
      for user_id in dict_sum[label]:
        for currency in dict_sum[label][user_id]:
          turnover = dict_sum[label][user_id][currency]["turnover"]
          margin = dict_sum[label][user_id][currency]["margin"]
          transactions = dict_sum[label][user_id][currency]["transactions"]
          record = {
                "date_archivated": date_archivated,
                "datetime": label,
                "user": user_id,
                "currency": currency,
                "turnover": turnover,
                "margin": margin,
                "transactions": transactions
            }
          batch.append(record)

          if len(batch) == BATCH_SIZE:
            db_GBPaySubscription_order_microservice.insert_many(batch)
            batch.clear()

    if batch:
        db_GBPaySubscription_order_microservice.insert_many(batch)

if __name__ == "__main__":
    tl.start()