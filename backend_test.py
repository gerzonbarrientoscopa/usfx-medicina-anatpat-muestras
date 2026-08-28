import requests
import sys
import json
from datetime import datetime

class PatologiaAPITester:
    def __init__(self, base_url="https://pathlab-results.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.admin_user = "admin@patologia.com"
        self.admin_password = "admin123"

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'PATCH':
                response = requests.patch(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                return True, response.json() if response.content else {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json().get('detail', response.text)
                    print(f"   Error: {error_detail}")
                except:
                    print(f"   Response: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_login(self):
        """Test admin login"""
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data={"correo": self.admin_user, "password": self.admin_password}
        )
        if success and 'token' in response:
            self.token = response['token']
            print(f"   Token obtained: {self.token[:50]}...")
            return True
        return False

    def test_auth_me(self):
        """Test auth me endpoint"""
        success, response = self.run_test(
            "Auth Me",
            "GET",
            "auth/me",
            200
        )
        return success and response.get('rol') == 'Administrador'

    def test_usuarios_crud(self):
        """Test usuarios CRUD operations"""
        print("\n📋 Testing Usuarios CRUD...")
        
        # Get usuarios
        success, usuarios = self.run_test("Get Usuarios", "GET", "usuarios", 200)
        if not success:
            return False

        # Create usuario
        test_usuario = {
            "codigo": f"TEST{datetime.now().strftime('%H%M%S')}",
            "nombre": "Usuario Test",
            "correo": f"test{datetime.now().strftime('%H%M%S')}@test.com",
            "password": "test123",
            "rol": "Medico"
        }
        success, created = self.run_test("Create Usuario", "POST", "usuarios", 200, test_usuario)
        if not success:
            return False

        # Update usuario
        update_data = {"nombre": "Usuario Test Actualizado"}
        success, _ = self.run_test("Update Usuario", "PUT", f"usuarios/{test_usuario['codigo']}", 200, update_data)
        if not success:
            return False

        # Delete usuario
        success, _ = self.run_test("Delete Usuario", "DELETE", f"usuarios/{test_usuario['codigo']}", 200)
        return success

    def test_tipos_muestras_crud(self):
        """Test tipos muestras CRUD operations"""
        print("\n📋 Testing Tipos Muestras CRUD...")
        
        # Get tipos muestras
        success, tipos = self.run_test("Get Tipos Muestras", "GET", "tipos-muestras", 200)
        if not success:
            return False

        # Create tipo muestra
        test_tipo = {
            "codigo": f"TT{datetime.now().strftime('%H%M%S')}",
            "numero": 999,
            "nombre": "Tipo Test"
        }
        success, created = self.run_test("Create Tipo Muestra", "POST", "tipos-muestras", 200, test_tipo)
        if not success:
            return False

        # Update tipo muestra
        update_data = {"nombre": "Tipo Test Actualizado", "numero": 999, "codigo": test_tipo["codigo"]}
        success, _ = self.run_test("Update Tipo Muestra", "PUT", f"tipos-muestras/{test_tipo['codigo']}", 200, update_data)
        if not success:
            return False

        # Delete tipo muestra
        success, _ = self.run_test("Delete Tipo Muestra", "DELETE", f"tipos-muestras/{test_tipo['codigo']}", 200)
        return success

    def test_muestras_crud(self):
        """Test muestras CRUD operations"""
        print("\n📋 Testing Muestras CRUD...")
        
        # Create tipo first for dependency
        test_tipo = {
            "codigo": f"TM{datetime.now().strftime('%H%M%S')}",
            "numero": 998,
            "nombre": "Tipo Para Muestra"
        }
        success, _ = self.run_test("Create Tipo for Muestra", "POST", "tipos-muestras", 200, test_tipo)
        if not success:
            return False

        # Get muestras
        success, muestras = self.run_test("Get Muestras", "GET", "muestras", 200)
        if not success:
            return False

        # Create muestra
        test_muestra = {
            "codigo": f"M{datetime.now().strftime('%H%M%S')}",
            "numero": 997,
            "nombre": "Muestra Test",
            "tipo_muestra_codigo": test_tipo["codigo"],
            "tipo_estudio": "Biopsia"
        }
        success, created = self.run_test("Create Muestra", "POST", "muestras", 200, test_muestra)
        if not success:
            return False

        # Get muestras by tipo
        success, _ = self.run_test("Get Muestras by Tipo", "GET", "muestras", 200, params={"tipo_muestra_codigo": test_tipo["codigo"]})
        if not success:
            return False

        # Delete muestra and tipo
        self.run_test("Delete Muestra", "DELETE", f"muestras/{test_muestra['codigo']}", 200)
        self.run_test("Delete Tipo Muestra", "DELETE", f"tipos-muestras/{test_tipo['codigo']}", 200)
        return True

    def test_tarifas_crud(self):
        """Test tarifas CRUD operations"""
        print("\n📋 Testing Tarifas CRUD...")
        
        # Create dependencies
        test_tipo = {
            "codigo": f"TT{datetime.now().strftime('%H%M%S')}",
            "numero": 996,
            "nombre": "Tipo Para Tarifa"
        }
        self.run_test("Create Tipo for Tarifa", "POST", "tipos-muestras", 200, test_tipo)

        test_muestra = {
            "codigo": f"MT{datetime.now().strftime('%H%M%S')}",
            "numero": 995,
            "nombre": "Muestra Para Tarifa",
            "tipo_muestra_codigo": test_tipo["codigo"],
            "tipo_estudio": "Citologia"
        }
        self.run_test("Create Muestra for Tarifa", "POST", "muestras", 200, test_muestra)

        # Get tarifas
        success, tarifas = self.run_test("Get Tarifas", "GET", "tarifas", 200)
        if not success:
            return False

        # Create tarifa
        test_tarifa = {
            "codigo": f"T{datetime.now().strftime('%H%M%S')}",
            "nombre": "Tarifa Test",
            "precio": 150.00,
            "nombre_descuento": "Descuento Test",
            "monto_descuento": 25.00,
            "muestra_codigo": test_muestra["codigo"],
            "vigente": True
        }
        success, created = self.run_test("Create Tarifa", "POST", "tarifas", 200, test_tarifa)
        if not success:
            return False

        # Get tarifas vigentes
        success, _ = self.run_test("Get Tarifas Vigentes", "GET", "tarifas", 200, params={"vigente": True})
        if not success:
            return False

        # Cleanup
        self.run_test("Delete Tarifa", "DELETE", f"tarifas/{test_tarifa['codigo']}", 200)
        self.run_test("Delete Muestra", "DELETE", f"muestras/{test_muestra['codigo']}", 200)
        self.run_test("Delete Tipo", "DELETE", f"tipos-muestras/{test_tipo['codigo']}", 200)
        return True

    def test_centros_salud_crud(self):
        """Test centros salud CRUD operations"""
        print("\n📋 Testing Centros Salud CRUD...")
        
        # Get centros
        success, centros = self.run_test("Get Centros Salud", "GET", "centros-salud", 200)
        if not success:
            return False

        # Create centro
        test_centro = {
            "codigo": f"C{datetime.now().strftime('%H%M%S')}",
            "nombre": "Centro Test",
            "direccion": "Av. Test 123",
            "telefono": "12345678",
            "email": f"centro{datetime.now().strftime('%H%M%S')}@test.com"
        }
        success, created = self.run_test("Create Centro Salud", "POST", "centros-salud", 200, test_centro)
        if not success:
            return False

        # Delete centro
        success, _ = self.run_test("Delete Centro Salud", "DELETE", f"centros-salud/{test_centro['codigo']}", 200)
        return success

    def test_pacientes_crud(self):
        """Test pacientes CRUD operations"""
        print("\n📋 Testing Pacientes CRUD...")
        
        # Get pacientes
        success, pacientes = self.run_test("Get Pacientes", "GET", "pacientes", 200)
        if not success:
            return False

        # Create paciente
        test_paciente = {
            "ci": f"1234{datetime.now().strftime('%H%M%S')}",
            "apellido_paterno": "Apellido",
            "apellido_materno": "Materno",
            "nombres": "Test Paciente",
            "sexo": "Masculino",
            "fecha_nacimiento": "1990-01-01",
            "direccion": "Calle Test 123",
            "telefono": "71234567"
        }
        success, created = self.run_test("Create Paciente", "POST", "pacientes", 200, test_paciente)
        if not success:
            return False

        # Search pacientes
        success, _ = self.run_test("Search Pacientes", "GET", "pacientes", 200, params={"search": "Test"})
        if not success:
            return False

        # Update telefono
        success, _ = self.run_test("Update Telefono", "PATCH", f"pacientes/{test_paciente['ci']}/telefono", 200, {"telefono": "78765432"})
        if not success:
            return False

        # Delete paciente
        success, _ = self.run_test("Delete Paciente", "DELETE", f"pacientes/{test_paciente['ci']}", 200)
        return success

    def test_tipos_flora_crud(self):
        """Test tipos flora CRUD operations"""
        print("\n📋 Testing Tipos Flora CRUD...")
        
        # Get tipos flora
        success, tipos = self.run_test("Get Tipos Flora", "GET", "tipos-flora", 200)
        if not success:
            return False

        # Create tipo flora
        test_flora = {
            "codigo": f"F{datetime.now().strftime('%H%M%S')}",
            "tipo": "Flora Test",
            "vigente": True
        }
        success, created = self.run_test("Create Tipo Flora", "POST", "tipos-flora", 200, test_flora)
        if not success:
            return False

        # Get tipos flora vigentes
        success, _ = self.run_test("Get Tipos Flora Vigentes", "GET", "tipos-flora", 200, params={"vigente": True})
        if not success:
            return False

        # Delete tipo flora
        success, _ = self.run_test("Delete Tipo Flora", "DELETE", f"tipos-flora/{test_flora['codigo']}", 200)
        return success

    def test_diagnosticos_crud(self):
        """Test diagnosticos CRUD operations"""
        print("\n📋 Testing Diagnosticos CRUD...")
        
        # Get diagnosticos
        success, diagnosticos = self.run_test("Get Diagnosticos", "GET", "diagnosticos", 200)
        if not success:
            return False

        # Create diagnostico
        test_diagnostico = {
            "codigo": f"D{datetime.now().strftime('%H%M%S')}",
            "diagnostico": "Diagnóstico Test",
            "vigente": True
        }
        success, created = self.run_test("Create Diagnostico", "POST", "diagnosticos", 200, test_diagnostico)
        if not success:
            return False

        # Delete diagnostico
        success, _ = self.run_test("Delete Diagnostico", "DELETE", f"diagnosticos/{test_diagnostico['codigo']}", 200)
        return success

    def test_bethesda_crud(self):
        """Test bethesda CRUD operations"""
        print("\n📋 Testing Bethesda CRUD...")
        
        # Get bethesda
        success, bethesda = self.run_test("Get Bethesda", "GET", "bethesda", 200)
        if not success:
            return False

        # Create bethesda
        test_bethesda = {
            "codigo": f"B{datetime.now().strftime('%H%M%S')}",
            "tipo": "Bethesda Test",
            "vigente": True
        }
        success, created = self.run_test("Create Bethesda", "POST", "bethesda", 200, test_bethesda)
        if not success:
            return False

        # Delete bethesda
        success, _ = self.run_test("Delete Bethesda", "DELETE", f"bethesda/{test_bethesda['codigo']}", 200)
        return success

    def test_estudios_workflow(self):
        """Test estudios creation and retrieval"""
        print("\n📋 Testing Estudios Workflow...")
        
        # Create dependencies
        test_centro = {
            "codigo": f"CE{datetime.now().strftime('%H%M%S')}",
            "nombre": "Centro Para Estudio",
            "direccion": "Av. Estudio 123",
            "telefono": "12345678",
            "email": f"estudio{datetime.now().strftime('%H%M%S')}@test.com"
        }
        self.run_test("Create Centro for Estudio", "POST", "centros-salud", 200, test_centro)

        test_paciente = {
            "ci": f"5678{datetime.now().strftime('%H%M%S')}",
            "apellido_paterno": "Paciente",
            "apellido_materno": "Estudio",
            "nombres": "Test Estudio",
            "sexo": "Femenino",
            "fecha_nacimiento": "1985-01-01",
            "direccion": "Calle Estudio 456",
            "telefono": "71234567"
        }
        self.run_test("Create Paciente for Estudio", "POST", "pacientes", 200, test_paciente)

        test_tipo = {
            "codigo": f"TE{datetime.now().strftime('%H%M%S')}",
            "numero": 994,
            "nombre": "Tipo Para Estudio"
        }
        self.run_test("Create Tipo for Estudio", "POST", "tipos-muestras", 200, test_tipo)

        test_muestra = {
            "codigo": f"ME{datetime.now().strftime('%H%M%S')}",
            "numero": 993,
            "nombre": "Muestra Para Estudio",
            "tipo_muestra_codigo": test_tipo["codigo"],
            "tipo_estudio": "Biopsia"
        }
        self.run_test("Create Muestra for Estudio", "POST", "muestras", 200, test_muestra)

        test_tarifa = {
            "codigo": f"TE{datetime.now().strftime('%H%M%S')}",
            "nombre": "Tarifa Para Estudio",
            "precio": 200.00,
            "nombre_descuento": "",
            "monto_descuento": 0.0,
            "muestra_codigo": test_muestra["codigo"],
            "vigente": True
        }
        self.run_test("Create Tarifa for Estudio", "POST", "tarifas", 200, test_tarifa)

        # Create estudio
        test_estudio = {
            "tipo_estudio": "Biopsia",
            "paciente_ci": test_paciente["ci"],
            "muestra_codigo": test_muestra["codigo"],
            "tarifa_codigo": test_tarifa["codigo"],
            "precio_final": 200.00,
            "medico_solicitante": "Dr. Test",
            "centro_salud_codigo": test_centro["codigo"]
        }
        success, created_estudio = self.run_test("Create Estudio", "POST", "estudios", 200, test_estudio)
        if not success:
            return False

        # Get estudios
        success, estudios = self.run_test("Get Estudios", "GET", "estudios", 200)
        if not success:
            return False

        # Get estudio by codigo
        if created_estudio and 'codigo' in created_estudio:
            success, estudio_detail = self.run_test("Get Estudio by Codigo", "GET", f"estudios/{created_estudio['codigo']}", 200)
            if not success:
                return False

        # Cleanup
        self.run_test("Delete Tarifa", "DELETE", f"tarifas/{test_tarifa['codigo']}", 200)
        self.run_test("Delete Muestra", "DELETE", f"muestras/{test_muestra['codigo']}", 200)
        self.run_test("Delete Tipo", "DELETE", f"tipos-muestras/{test_tipo['codigo']}", 200)
        self.run_test("Delete Paciente", "DELETE", f"pacientes/{test_paciente['ci']}", 200)
        self.run_test("Delete Centro", "DELETE", f"centros-salud/{test_centro['codigo']}", 200)
        
        return True

def main():
    print("🧪 Starting Patología System API Tests")
    print("=" * 50)
    
    tester = PatologiaAPITester()
    
    # Login first
    if not tester.test_login():
        print("❌ Login failed, stopping tests")
        return 1

    # Test auth
    if not tester.test_auth_me():
        print("❌ Auth me failed")
        return 1

    # Test all CRUD operations
    test_functions = [
        tester.test_usuarios_crud,
        tester.test_tipos_muestras_crud,
        tester.test_muestras_crud,
        tester.test_tarifas_crud,
        tester.test_centros_salud_crud,
        tester.test_pacientes_crud,
        tester.test_tipos_flora_crud,
        tester.test_diagnosticos_crud,
        tester.test_bethesda_crud,
        tester.test_estudios_workflow
    ]

    for test_func in test_functions:
        try:
            if not test_func():
                print(f"❌ {test_func.__name__} failed")
        except Exception as e:
            print(f"❌ {test_func.__name__} error: {str(e)}")

    # Print results
    print("\n" + "=" * 50)
    print(f"📊 Final Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    print(f"🎯 Success Rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())