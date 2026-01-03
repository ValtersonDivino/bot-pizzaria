from flask import Flask, request
from groq import Groq
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut
import math
import re

app = Flask(__name__)

# --- 1. CONFIGURAÇÕES ---
client = Groq(api_key="SUA_CHAVE_AQUI")

# DADOS DA SUA LOJA
CEP_LOJA = "65058-009" 
ENDERECO_VISUAL = "Rua 13, Unidade 205, Casa 13 - Cidade Operária"
LINK_CATALOGO = "https://wa.me/c/559885836982"

# Configuração do Mapas (Geopy)
geolocator = Nominatim(user_agent="bot_pizzaria_cidade_operaria_v1")

# Variáveis globais para guardar a localização da loja
loja_lat = 0.0
loja_lon = 0.0

# --- 2. CALIBRAGEM INICIAL (Roda quando liga o servidor) ---
def configurar_loja():
    global loja_lat, loja_lon
    print(f"📍 Buscando localização da loja no CEP {CEP_LOJA}...")
    try:
        # Tenta achar o CEP exato
        location = geolocator.geocode(f"{CEP_LOJA}, São Luís, MA, Brazil", timeout=10)
        if location:
            loja_lat = location.latitude
            loja_lon = location.longitude
            print(f"✅ Loja localizada com sucesso! Lat: {loja_lat}, Lon: {loja_lon}")
        else:
            # Se falhar, usa coordenadas aproximada da Cidade Operária (Backup)
            print("⚠️ CEP da loja não achado no mapa. Usando backup.")
            loja_lat = -2.575820
            loja_lon = -44.223590
    except Exception as e:
        print(f"Erro ao buscar loja: {e}. Usando backup.")
        loja_lat = -2.575820
        loja_lon = -44.223590

# --- 3. FUNÇÕES MATEMÁTICAS ---
def calcular_distancia(lat1, lon1, lat2, lon2):
    R = 6371 # Raio da Terra em km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2) * math.sin(dlat/2) + \
        math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * \
        math.sin(dlon/2) * math.sin(dlon/2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    distancia = R * c
    return distancia

def calcular_taxa(distancia_km):
    # TABELA DE PREÇOS (Pode ajustar aqui)
    if distancia_km <= 1.5: return 5.00  # Bem pertinho
    elif distancia_km <= 3.0: return 7.00
    elif distancia_km <= 5.0: return 10.00
    elif distancia_km <= 8.0: return 15.00
    else: return None # Acima de 8km não entrega

def buscar_coords_por_cep(cep_texto):
    try:
        cep_limpo = re.sub(r'\D', '', cep_texto)
        location = geolocator.geocode(f"{cep_limpo}, São Luís, Maranhão, Brazil", timeout=10)
        if location:
            return location.latitude, location.longitude
        return None, None
    except:
        return None, None

# --- 4. CÉREBRO DA IA ---
SYSTEM_PROMPT = f"""
Você é o atendente da "Good Pizza" (Cidade Operária).
Seu objetivo é vender e organizar a entrega.

ETAPAS OBRIGATÓRIAS:
1. Pergunte: "É para **ENTREGA** ou **RETIRADA**?"
2. Se RETIRADA: 
   - Passe o endereço: {ENDERECO_VISUAL}
   - Peça o NOME para separar o pedido.
3. Se ENTREGA:
   - Peça a **Localização Atual** (clipe do Zap) OU o **CEP**.
   - O Sistema vai calcular a taxa.
   - Se o sistema confirmar a taxa, diga o valor e peça: "Nome completo e Número da casa/apto".
   - Se o sistema disser que é longe, peça desculpas e diga que não entregamos lá.

IMPORTANTE: O link do cardápio é {LINK_CATALOGO}
"""

@app.route('/whatsapp', methods=['POST'])
def whatsapp_reply():
    msg_usuario = request.values.get('Body', '').strip()
    lat_usuario = request.values.get('Latitude')
    lon_usuario = request.values.get('Longitude')
    
    msg_sistema = ""
    distancia = 0
    taxa = 0
    
    # Lógica de Localização
    lat_destino, lon_destino = None, None

    if lat_usuario and lon_usuario:
        # Cliente mandou clipe
        lat_destino, lon_destino = float(lat_usuario), float(lon_usuario)
    elif re.search(r'\d{5}-?\d{3}', msg_usuario):
        # Cliente digitou CEP
        cep_cliente = re.search(r'\d{5}-?\d{3}', msg_usuario).group()
        lat_destino, lon_destino = buscar_coords_por_cep(cep_cliente)
        if not lat_destino:
            msg_sistema = "[SISTEMA: CEP do cliente não encontrado. Peça a localização pelo clipe.]"

    # Se temos destino, calcula a conta
    if lat_destino and lon_destino:
        distancia = calcular_distancia(loja_lat, loja_lon, lat_destino, lon_destino)
        taxa = calcular_taxa(distancia)
        
        if taxa is None:
            msg_sistema = f"[SISTEMA: Distância {distancia:.1f}km. ALERTA: MUITO LONGE. Não entregamos. Avise o cliente.]"
        else:
            msg_sistema = f"[SISTEMA: Distância {distancia:.1f}km. TAXA DE ENTREGA: R$ {taxa:.2f}. Informe o valor.]"

    # Conversa com a IA
    try:
        mensagens = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": msg_usuario}
        ]
        if msg_sistema:
            mensagens.append({"role": "system", "content": msg_sistema})

        resposta = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=mensagens,
            temperature=0.6
        )
        return str(resposta.choices[0].message.content)
    except Exception as e:
        return f"Erro: {e}"

# Roda a configuração da loja antes de iniciar o servidor
configurar_loja()

if __name__ == '__main__':
    app.run(port=5000)