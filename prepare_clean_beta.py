from app.services.test_data_service import TestDataService

print("================================")
print("PREPARANDO CLEAN BETA")
print("================================")

result = TestDataService.prepare_production()

print(result)

print("================================")
print("FINALIZADO")
print("================================")