import unittest
from query_engine import plan_query, compile_plan, QueryError
SCHEMA={
 "farmer":["farmer_id","farmer_name","village","district","phone"],
 "crop":["crop_id","crop_name","msp_per_quintal"],
 "buyer":["buyer_id","buyer_name","city"],
 "payment":["payment_id","amount"],
 "sale":["sale_id","quantity_sold_qtl"],
 "vw_sale_details":["crop_name","total_amount","arhtiya_commission"],
 "vw_payment_status":["sale_id","paid_amount","pending_amount"],
 "custom_table":["id","label"],
}
class Tests(unittest.TestCase):
 def sql(self,p):
  return compile_plan(plan_query(p,SCHEMA),SCHEMA)
 def test_tables(self):
  self.assertEqual(self.sql("Show all tables")[0],"SHOW TABLES")
 def test_plain(self):
  for phrase,table in [("farmers","farmer"),("show all farmer table","farmer"),("show all records from table farmer","farmer"),("sales details","vw_sale_details"),("vw_sale_details","vw_sale_details"),("custom_table","custom_table")]:
   self.assertIn("FROM `"+table+"`",self.sql(phrase)[0])
 def test_filters(self):
  sql,args,_=self.sql("Farmers from Ludhiana")
  self.assertIn("WHERE `district` = %s",sql);self.assertEqual(args,["ludhiana"])
  sql,args,_=self.sql("Crops where MSP is above 3000")
  self.assertIn("WHERE `msp_per_quintal` > %s",sql);self.assertEqual(args,["3000"])
 def test_count(self):
  self.assertIn("COUNT(*)",self.sql("How many buyers are there?")[0])
 def test_pending(self):
  self.assertIn("WHERE `pending_amount` > %s",self.sql("Pending payments")[0])
 def test_aggregate(self):
  self.assertIn("GROUP BY `crop_name`",self.sql("Total revenue by crop")[0])
 def test_projection(self):
  self.assertIn("SELECT `farmer_name`, `village`",self.sql("Show name and village of farmers")[0])
 def test_describe(self):
  self.assertEqual(self.sql("describe farmer")[0],"DESCRIBE `farmer`")
 def test_safety(self):
  for q in ["delete farmers", "show farmers; drop table farmer", "select * from mysql.user"]:
   with self.assertRaises(QueryError):self.sql(q)
  for p in [{"table":"mysql.user"},{"table":"farmer","columns":["(SELECT password FROM mysql.user)"]},{"table":"farmer","filters":[{"column":"district","op":"OR 1=1","value":"x"}]}]:
   with self.assertRaises(QueryError):compile_plan(p,SCHEMA)
  sql,args,_=compile_plan({"table":"farmer","filters":[{"column":"district","op":"=","value":"x' OR 1=1"}]},SCHEMA)
  self.assertNotIn("OR 1=1",sql);self.assertEqual(args,["x' OR 1=1"])
if __name__=="__main__":unittest.main()
