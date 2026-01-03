import os
from groq import Groq

# --- CONFIGURAÇÃO ---
# Cole sua chave da GROQ aqui dentro das aspas
client = Groq(api_key="SUA_CHAVE_AQUI")

LINK_CATALOGO = "https://wa.me/c/559885836982"

# O Cérebro da IA
SYSTEM_PROMPT = f"""
Você é o atendente da "Good Pizza".
O cliente acabou de mandar mensagem.
Seja muito simpático e breve.
Agradeça o contato e diga para ele clicar no link abaixo para ver as fotos e montar o pedido.
Diga que atendemos Lasanhas, Pizzas e Macarronadas.

IMPORTANTE: O link para o pedido é: {LINK_CATALOGO}
"""

def gerar_resposta(mensagem_usuario):
    try:
        print("... (Pensando) ...")
        resposta = client.chat.completions.create(
            model="llama-3.3-70b-versatile", # Modelo Grátis
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": mensagem_usuario}
            ],
            temperature=0.7
        )
        texto_base = resposta.choices[0].message.content
        
        # Garante que o link apareça
        if LINK_CATALOGO not in texto_base:
            texto_final = f"{texto_base}\n\n👇 *Acesse nosso cardápio:* {LINK_CATALOGO}"
        else:
            texto_final = texto_base
            
        return texto_final
    except Exception as e:
        return f"Erro: {e}"

# --- AQUI COMEÇA A CONVERSA ---
print("\n" + "="*50)
print("   SIMULADOR WHATSAPP - GOOD PIZZA")
print("="*50)
print("Bot: Olá! (Digite 'sair' para fechar)")

while True:
    # O comando input() é o que libera para você digitar!
    msg_cliente = input("\nVocê: ")
    
    if msg_cliente.lower() in ['sair', 'exit']:
        break
        
    resposta_bot = gerar_resposta(msg_cliente)
    print(f"Bot: {resposta_bot}")