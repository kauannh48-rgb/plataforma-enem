import streamlit as st
import sqlite3
import json
import random
from datetime import datetime

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Plataforma ENEM IA", layout="centered")

# --- FUNÇÕES DE BANCO DE DADOS ---
def conectar_db():
    return sqlite3.connect('enem_simulado.db')

def criar_tabelas():
    conn = conectar_db()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS questoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            disciplina TEXT, enunciado TEXT, alternativas TEXT,
            letra_correta TEXT, explicacao TEXT, dificuldade TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS resultados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT, acertos INTEGER, total INTEGER
        )
    ''')
    
    # Se estiver vazio, popula com dados
    cursor.execute('SELECT count(*) FROM questoes')
    if cursor.fetchone()[0] == 0:
        questoes_seed = [
            ("Matemática", "Um produto custava R$ 100 e teve aumento de 20%, depois desconto de 20%. Qual preço final?", 
             json.dumps({"A": "100", "B": "96", "C": "98", "D": "104", "E": "92"}), "B", "100 + 20% = 120. 120 - 20% (24) = 96.", "Média"),
            ("História", "Quem proclamou a independência do Brasil?", 
             json.dumps({"A": "D. Pedro II", "B": "D. Pedro I", "C": "Deodoro", "D": "Vargas", "E": "Lula"}), "B", "Foi D. Pedro I em 1822.", "Fácil"),
            ("Química", "Qual o símbolo do Ouro na tabela periódica?", 
             json.dumps({"A": "Ou", "B": "Ag", "C": "Au", "D": "Fe", "E": "O"}), "C", "Vem do latim Aurum.", "Média")
        ]
        cursor.executemany('INSERT INTO questoes (disciplina, enunciado, alternativas, letra_correta, explicacao, dificuldade) VALUES (?, ?, ?, ?, ?, ?)', questoes_seed)
        conn.commit()
    conn.close()

# --- INICIALIZAÇÃO ---
criar_tabelas()

# Controle de Sessão (Para o site lembrar onde você está)
if 'pagina' not in st.session_state:
    st.session_state.pagina = 'home'
if 'acertos' not in st.session_state:
    st.session_state.acertos = 0

# --- TELA: HOME ---
if st.session_state.pagina == 'home':
    st.title("🎓 Plataforma de Estudos ENEM")
    st.write("Bem-vindo ao seu simulador inteligente.")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🚀 Iniciar Simulado (3 Questões)"):
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM questoes ORDER BY RANDOM() LIMIT 3')
            st.session_state.questoes_atuais = cursor.fetchall()
            conn.close()
            st.session_state.indice_q = 0
            st.session_state.acertos = 0
            st.session_state.pagina = 'quiz'
            st.rerun()
            
    with col2:
        if st.button("📊 Ver Histórico"):
            conn = conectar_db()
            df = conn.execute('SELECT data, acertos, total FROM resultados ORDER BY id DESC').fetchall()
            conn.close()
            st.write("Últimos resultados:")
            for row in df:
                st.info(f"📅 {row[0]} | ✅ {row[1]}/{row[2]}")

# --- TELA: QUIZ ---
elif st.session_state.pagina == 'quiz':
    q_atual = st.session_state.questoes_atuais[st.session_state.indice_q]
    # q_atual estrutura: (id, disc, enun, alts, correta, expl, dif)
    
    st.progress((st.session_state.indice_q + 1) / len(st.session_state.questoes_atuais))
    st.subheader(f"{q_atual[1]} ({q_atual[6]})")
    st.write(q_atual[2])
    
    alternativas = json.loads(q_atual[3])
    opcao = st.radio("Escolha uma opção:", list(alternativas.keys()), format_func=lambda x: f"{x}) {alternativas[x]}")
    
    if st.button("Confirmar Resposta"):
        if opcao == q_atual[4]:
            st.success("✅ Correto!")
            st.session_state.acertos += 1
        else:
            st.error(f"❌ Errado! A correta era {q_atual[4]}.")
            st.warning(f"💡 Explicação: {q_atual[5]}")
        
        # Botão Próximo
        if st.session_state.indice_q < len(st.session_state.questoes_atuais) - 1:
            if st.button("Próxima Questão ➡️"):
                st.session_state.indice_q += 1
                st.rerun()
        else:
            if st.button("Finalizar Simulado 🏁"):
                conn = conectar_db()
                conn.execute('INSERT INTO resultados (data, acertos, total) VALUES (?, ?, ?)', 
                             (datetime.now().strftime("%d/%m %H:%M"), st.session_state.acertos, len(st.session_state.questoes_atuais)))
                conn.commit()
                conn.close()
                st.session_state.pagina = 'resultado'
                st.rerun()

# --- TELA: RESULTADO ---
elif st.session_state.pagina == 'resultado':
    st.balloons()
    st.title("Resultado Final")
    nota = (st.session_state.acertos / len(st.session_state.questoes_atuais)) * 1000
    st.metric("Sua Nota TRI (Simulada)", f"{nota:.0f}")
    st.write(f"Você acertou {st.session_state.acertos} questões.")
    
    if st.button("Voltar ao Início"):
        st.session_state.pagina = 'home'
        st.rerun()