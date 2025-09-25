import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime, date
import calendar

# Conexão com o banco de dados SQLite
def init_db():
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    # Tabela de categorias
    c.execute('''CREATE TABLE IF NOT EXISTS categorias
                 (id INTEGER PRIMARY KEY, nome TEXT UNIQUE)''')
    # Inserir categorias pré-definidas se não existirem
    categorias_pre = ['Alimentação', 'Transporte', 'Moradia', 'Lazer', 'Saúde', 'Outros']
    for cat in categorias_pre:
        c.execute("INSERT OR IGNORE INTO categorias (nome) VALUES (?)", (cat,))
    
    # Tabela de receitas
    c.execute('''CREATE TABLE IF NOT EXISTS receitas
                 (id INTEGER PRIMARY KEY, valor REAL, data TEXT)''')
    
    # Tabela de gastos_pontuais
    c.execute('''CREATE TABLE IF NOT EXISTS gastos_pontuais
                 (id INTEGER PRIMARY KEY, valor REAL, data TEXT, categoria_id INTEGER,
                  FOREIGN KEY(categoria_id) REFERENCES categorias (id))''')
    
    # Tabela de despesas_fixas
    c.execute('''CREATE TABLE IF NOT EXISTS despesas_fixas
                 (id INTEGER PRIMARY KEY, valor REAL, dia_vencimento INTEGER, categoria_id INTEGER,
                  FOREIGN KEY(categoria_id) REFERENCES categorias (id))''')
    
    conn.commit()
    conn.close()

# Classe principal do App
class AppFinanceiro:
    def __init__(self, root):
        self.root = root
        self.root.title("Controle Financeiro - Dashboard")
        self.root.geometry("800x600")
        
        init_db()  # Inicializa o DB na primeira execução
        
        # Frame principal com abas
        notebook = ttk.Notebook(root)
        notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Aba Dashboard
        self.frame_dashboard = ttk.Frame(notebook)
        notebook.add(self.frame_dashboard, text='Dashboard')
        self.atualizar_dashboard()
        
        # Aba Receitas
        self.frame_receitas = ttk.Frame(notebook)
        notebook.add(self.frame_receitas, text='Adicionar Receita')
        self.criar_form_receita()
        
        # Aba Gastos Pontuais
        self.frame_gastos_pont = ttk.Frame(notebook)
        notebook.add(self.frame_gastos_pont, text='Gastos Pontuais')
        self.criar_form_gasto_pontual()
        
        # Aba Despesas Fixas
        self.frame_despesas_fix = ttk.Frame(notebook)
        notebook.add(self.frame_despesas_fix, text='Despesas Fixas')
        self.criar_form_despesa_fixa()
        
        # Aba Categorias
        self.frame_cats = ttk.Frame(notebook)
        notebook.add(self.frame_cats, text='Gerenciar Categorias')
        self.criar_form_categorias()
    
    def get_conn(self):
        return sqlite3.connect('financas.db')
    
    def get_categorias(self):
        conn = self.get_conn()
        c = conn.cursor()
        c.execute("SELECT id, nome FROM categorias")
        cats = c.fetchall()
        conn.close()
        return cats
    
    def calcular_saldo(self):
        conn = self.get_conn()
        c = conn.cursor()
        
        # Receitas totais (simplificado: soma todas, sem filtro de mês)
        c.execute("SELECT SUM(valor) FROM receitas")
        receitas = c.fetchone()[0] or 0
        
        # Gastos pontuais totais
        c.execute("SELECT SUM(valor) FROM gastos_pontuais")
        gastos_pont = c.fetchone()[0] or 0
        
        # Despesas fixas: soma para o mês atual
        hoje = date.today()
        mes_atual = hoje.month
        ano_atual = hoje.year
        num_dias_mes = calendar.monthrange(ano_atual, mes_atual)[1]
        despesas_fix_mes = 0
        c.execute("SELECT valor, dia_vencimento FROM despesas_fixas")
        for valor, dia_venc in c.fetchall():
            if dia_venc <= hoje.day:  # Considera vencidas ou pendentes no mês
                despesas_fix_mes += valor
            # Para simplicidade, soma todas as fixas do mês atual
        conn.close()
        
        return receitas - gastos_pont - despesas_fix_mes
    
    def orcamento_diario(self):
        saldo = self.calcular_saldo()
        hoje = date.today()
        _, num_dias_mes = calendar.monthrange(hoje.year, hoje.month)
        dias_restantes = num_dias_mes - hoje.day + 1
        if dias_restantes > 0:
            return saldo / dias_restantes
        return 0
    
    def atualizar_dashboard(self):
        for widget in self.frame_dashboard.winfo_children():
            widget.destroy()
        
        saldo = self.calcular_saldo()
        orc_diario = self.orcamento_diario()
        
        # Labels principais
        ttk.Label(self.frame_dashboard, text="Dashboard Financeiro", font=('Arial', 16, 'bold')).pack(pady=10)
        
        ttk.Label(self.frame_dashboard, text=f"Saldo Total: R$ {saldo:.2f}", font=('Arial', 12)).pack(pady=5)
        ttk.Label(self.frame_dashboard, text=f"Orçamento Diário Sugerido: R$ {orc_diario:.2f}", font=('Arial', 12)).pack(pady=5)
        
        # Tabela de transações recentes (simplificada)
        tree = ttk.Treeview(self.frame_dashboard, columns=('Tipo', 'Valor', 'Data'), show='headings', height=10)
        tree.heading('Tipo', text='Tipo')
        tree.heading('Valor', text='Valor')
        tree.heading('Data', text='Data')
        tree.pack(fill='both', expand=True, pady=10)
        
        conn = self.get_conn()
        c = conn.cursor()
        # Exemplo: listar últimas 10 transações (receitas + gastos)
        c.execute("SELECT 'Receita' as tipo, valor, data FROM receitas ORDER BY data DESC LIMIT 5 "
                  "UNION ALL SELECT 'Gasto Pontual' as tipo, valor, data FROM gastos_pontuais ORDER BY data DESC LIMIT 5")
        for row in c.fetchall():
            tree.insert('', 'end', values=row)
        conn.close()
        
        # Botão para atualizar
        ttk.Button(self.frame_dashboard, text="Atualizar", command=self.atualizar_dashboard).pack(pady=5)
    
    def criar_form_receita(self):
        ttk.Label(self.frame_receitas, text="Adicionar Receita", font=('Arial', 14)).pack(pady=10)
        
        ttk.Label(self.frame_receitas, text="Valor:").pack()
        self.entry_valor_rec = ttk.Entry(self.frame_receitas)
        self.entry_valor_rec.pack(pady=5)
        
        ttk.Label(self.frame_receitas, text="Data (YYYY-MM-DD):").pack()
        self.entry_data_rec = ttk.Entry(self.frame_receitas)
        self.entry_data_rec.insert(0, datetime.now().strftime('%Y-%m-%d'))
        self.entry_data_rec.pack(pady=5)
        
        ttk.Button(self.frame_receitas, text="Salvar", command=self.salvar_receita).pack(pady=10)
    
    def salvar_receita(self):
        valor = float(self.entry_valor_rec.get() or 0)
        data = self.entry_data_rec.get()
        if valor > 0 and data:
            conn = self.get_conn()
            c = conn.cursor()
            c.execute("INSERT INTO receitas (valor, data) VALUES (?, ?)", (valor, data))
            conn.commit()
            conn.close()
            messagebox.showinfo("Sucesso", "Receita salva!")
            self.entry_valor_rec.delete(0, tk.END)
            self.entry_data_rec.delete(0, tk.END)
            self.atualizar_dashboard()
        else:
            messagebox.showerror("Erro", "Preencha valor e data válidos!")
    
    def criar_form_gasto_pontual(self):
        ttk.Label(self.frame_gastos_pont, text="Adicionar Gasto Pontual", font=('Arial', 14)).pack(pady=10)
        
        ttk.Label(self.frame_gastos_pont, text="Valor:").pack()
        self.entry_valor_gast = ttk.Entry(self.frame_gastos_pont)
        self.entry_valor_gast.pack(pady=5)
        
        ttk.Label(self.frame_gastos_pont, text="Data (YYYY-MM-DD):").pack()
        self.entry_data_gast = ttk.Entry(self.frame_gastos_pont)
        self.entry_data_gast.insert(0, datetime.now().strftime('%Y-%m-%d'))
        self.entry_data_gast.pack(pady=5)
        
        ttk.Label(self.frame_gastos_pont, text="Categoria:").pack()
        self.combo_cat_gast = ttk.Combobox(self.frame_gastos_pont, values=[cat[1] for cat in self.get_categorias()])
        self.combo_cat_gast.pack(pady=5)
        
        ttk.Button(self.frame_gastos_pont, text="Salvar", command=self.salvar_gasto_pontual).pack(pady=10)
    
    def salvar_gasto_pontual(self):
        valor = float(self.entry_valor_gast.get() or 0)
        data = self.entry_data_gast.get()
        cat_nome = self.combo_cat_gast.get()
        if valor > 0 and data and cat_nome:
            conn = self.get_conn()
            c = conn.cursor()
            c.execute("SELECT id FROM categorias WHERE nome=?", (cat_nome,))
            cat_id = c.fetchone()[0]
            c.execute("INSERT INTO gastos_pontuais (valor, data, categoria_id) VALUES (?, ?, ?)", (valor, data, cat_id))
            conn.commit()
            conn.close()
            messagebox.showinfo("Sucesso", "Gasto pontual salvo!")
            self.entry_valor_gast.delete(0, tk.END)
            self.entry_data_gast.delete(0, tk.END)
            self.combo_cat_gast.set('')
            self.atualizar_dashboard()
        else:
            messagebox.showerror("Erro", "Preencha todos os campos!")
    
    def criar_form_despesa_fixa(self):
        ttk.Label(self.frame_despesas_fix, text="Adicionar Despesa Fixa Mensal", font=('Arial', 14)).pack(pady=10)
        
        ttk.Label(self.frame_despesas_fix, text="Valor:").pack()
        self.entry_valor_fix = ttk.Entry(self.frame_despesas_fix)
        self.entry_valor_fix.pack(pady=5)
        
        ttk.Label(self.frame_despesas_fix, text="Dia de Vencimento (1-31):").pack()
        self.entry_dia_venc = ttk.Entry(self.frame_despesas_fix)
        self.entry_dia_venc.pack(pady=5)
        
        ttk.Label(self.frame_despesas_fix, text="Categoria:").pack()
        self.combo_cat_fix = ttk.Combobox(self.frame_despesas_fix, values=[cat[1] for cat in self.get_categorias()])
        self.combo_cat_fix.pack(pady=5)
        
        ttk.Button(self.frame_despesas_fix, text="Salvar", command=self.salvar_despesa_fixa).pack(pady=10)
    
    def salvar_despesa_fixa(self):
        valor = float(self.entry_valor_fix.get() or 0)
        dia_venc = int(self.entry_dia_venc.get() or 0)
        cat_nome = self.combo_cat_fix.get()
        if valor > 0 and 1 <= dia_venc <= 31 and cat_nome:
            conn = self.get_conn()
            c = conn.cursor()
            c.execute("SELECT id FROM categorias WHERE nome=?", (cat_nome,))
            cat_id = c.fetchone()[0]
            c.execute("INSERT INTO despesas_fixas (valor, dia_vencimento, categoria_id) VALUES (?, ?, ?)", 
                      (valor, dia_venc, cat_id))
            conn.commit()
            conn.close()
            messagebox.showinfo("Sucesso", "Despesa fixa salva!")
            self.entry_valor_fix.delete(0, tk.END)
            self.entry_dia_venc.delete(0, tk.END)
            self.combo_cat_fix.set('')
            self.atualizar_dashboard()
        else:
            messagebox.showerror("Erro", "Preencha valor, dia válido (1-31) e categoria!")
    
    def criar_form_categorias(self):
        ttk.Label(self.frame_cats, text="Gerenciar Categorias", font=('Arial', 14)).pack(pady=10)
        
        # Lista de categorias atuais
        self.tree_cats = ttk.Treeview(self.frame_cats, columns=('ID', 'Nome'), show='headings')
        self.tree_cats.heading('ID', text='ID')
        self.tree_cats.heading('Nome', text='Nome')
        self.tree_cats.pack(pady=10)
        self.atualizar_lista_categorias()
        
        ttk.Label(self.frame_cats, text="Nova Categoria:").pack()
        self.entry_nova_cat = ttk.Entry(self.frame_cats)
        self.entry_nova_cat.pack(pady=5)
        
        ttk.Button(self.frame_cats, text="Adicionar", command=self.adicionar_categoria).pack(pady=5)
    
    def atualizar_lista_categorias(self):
        for item in self.tree_cats.get_children():
            self.tree_cats.delete(item)
        for cat in self.get_categorias():
            self.tree_cats.insert('', 'end', values=cat)
    
    def adicionar_categoria(self):
        nome = self.entry_nova_cat.get().strip()
        if nome and nome not in [cat[1] for cat in self.get_categorias()]:
            conn = self.get_conn()
            c = conn.cursor()
            c.execute("INSERT INTO categorias (nome) VALUES (?)", (nome,))
            conn.commit()
            conn.close()
            messagebox.showinfo("Sucesso", "Categoria adicionada!")
            self.entry_nova_cat.delete(0, tk.END)
            self.atualizar_lista_categorias()
            # Atualiza combos em outras abas
            self.combo_cat_gast['values'] = [cat[1] for cat in self.get_categorias()]
            self.combo_cat_fix['values'] = [cat[1] for cat in self.get_categorias()]
        else:
            messagebox.showerror("Erro", "Nome inválido ou categoria já existe!")

# Executar o app
if __name__ == "__main__":
    root = tk.Tk()
    app = AppFinanceiro(root)
    root.mainloop()
