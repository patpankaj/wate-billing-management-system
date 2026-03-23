import os
import django
from django.db import connection

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "water_billing_system.settings")
django.setup()

def fix_constraints():
    print("--- Fixing Foreign Key Constraints ---")
    
    with connection.cursor() as cursor:
        # 1. wbms_transactions (User FK)
        print("Fixing wbms_transactions FK...")
        try:
            # First, try to identify the exact constraint name if possible, or try common name
            # Error message said: wbms_transactions_user_id_3271d913_fk_wbms_users_id
            constraint_name = "wbms_transactions_user_id_3271d913_fk_wbms_users_id"
            
            cursor.execute(f'ALTER TABLE "wbms_transactions" DROP CONSTRAINT IF EXISTS "{constraint_name}";')
            cursor.execute(f"""
                ALTER TABLE "wbms_transactions" 
                ADD CONSTRAINT "{constraint_name}" 
                FOREIGN KEY ("user_id") 
                REFERENCES "wbms_users" ("id") 
                ON DELETE SET NULL 
                DEFERRABLE INITIALLY DEFERRED;
            """)
            print("Successfully updated wbms_transactions constraint.")
        except Exception as e:
            print(f"Error fixing transactions: {e}")

        # 2. wbms_water_meters (User FK)
        print("Fixing wbms_water_meters FK...")
        try:
            # Error message said: water_meters_user_id_7e063bc8_fk_wbms_users_id
            constraint_name = "water_meters_user_id_7e063bc8_fk_wbms_users_id"
            
            cursor.execute(f'ALTER TABLE "wbms_water_meters" DROP CONSTRAINT IF EXISTS "{constraint_name}";')
            cursor.execute(f"""
                ALTER TABLE "wbms_water_meters" 
                ADD CONSTRAINT "{constraint_name}" 
                FOREIGN KEY ("user_id") 
                REFERENCES "wbms_users" ("id") 
                ON DELETE SET NULL 
                DEFERRABLE INITIALLY DEFERRED;
            """)
            print("Successfully updated wbms_water_meters constraint.")
        except Exception as e:
            print(f"Error fixing water meters: {e}")

    print("--- Constraints Fixed Successfully ---")

if __name__ == "__main__":
    fix_constraints()
