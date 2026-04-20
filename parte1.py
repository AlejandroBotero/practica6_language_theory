#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Programa de Análisis Sintáctico y Evaluación de Atributos
Gramática:
    E -> T (('+' | '-') T)*
    T -> F (('*' | '/') F)*
    F -> '(' E ')' | num
"""

import tkinter as tk
from tkinter import scrolledtext, messagebox
import tkinter.font as tkFont
from math import sqrt


class Node:
    """Nodo del árbol de derivación con atributos sintetizados"""
    def __init__(self, label, children=None, lexval=None):
        self.label    = label
        self.children = children or []
        self.val      = lexval

    def __repr__(self):
        return f"Node({self.label}, val={self.val})"


# ---------------------------------------------------------------------------
# Tokenizer
# ---------------------------------------------------------------------------

def tokenize(expr: str):
    tokens = []
    i = 0
    while i < len(expr):
        ch = expr[i]
        if ch.isspace():
            i += 1
        elif ch.isdigit():
            j = i
            while j < len(expr) and expr[j].isdigit():
                j += 1
            tokens.append(("NUM", int(expr[i:j])))
            i = j
        elif ch in "+-*/()":
            tokens.append(("OP", ch))
            i += 1
        else:
            raise ValueError(f"Unexpected character: {ch!r}")
    tokens.append(("EOF", None))
    return tokens


# ---------------------------------------------------------------------------
# Recursive-descent parser that builds the parse tree
# ---------------------------------------------------------------------------

class Parser:
    """Analizador sintáctico descendente recursivo que construye el árbol de derivación"""
    def __init__(self, expr: str):
        self.tokens = tokenize(expr)
        self.pos    = 0

    def peek(self):
        return self.tokens[self.pos]

    def consume(self, expected_val=None):
        tok = self.tokens[self.pos]
        if expected_val is not None and tok[1] != expected_val:
            raise SyntaxError(f"Expected '{expected_val}', got {tok!r}")
        self.pos += 1
        return tok

    # E -> T { ('+' | '-') T }*
    def parse_E(self):
        node = self.parse_T()
        while self.peek()[1] in ("+", "-"):
            op   = self.consume()[1]
            right = self.parse_T()
            node = Node(f"E({op})", [node, right])
        return node

    # T -> F { ('*' | '/') F }*
    def parse_T(self):
        node = self.parse_F()
        while self.peek()[1] in ("*", "/"):
            op    = self.consume()[1]
            right = self.parse_F()
            node  = Node(f"T({op})", [node, right])
        return node

    # F -> '(' E ')' | num
    def parse_F(self):
        tok = self.peek()
        if tok[0] == "NUM":
            self.consume()
            return Node(f"num({tok[1]})", lexval=tok[1])
        elif tok[1] == "(":
            self.consume("(")
            inner = self.parse_E()
            self.consume(")")
            return Node("F(E)", [inner])
        else:
            raise SyntaxError(f"Unexpected token: {tok!r}")

    def parse(self):
        tree = self.parse_E()
        if self.peek()[0] != "EOF":
            raise SyntaxError("Unexpected tokens after expression.")
        return tree


# ---------------------------------------------------------------------------
# Attribute evaluator — post-order (bottom-up)
# ---------------------------------------------------------------------------

def evaluate(node: Node, order_log: list):
    """Recursively assign .val to every node, post-order (children first)."""
    for child in node.children:
        evaluate(child, order_log)

    label = node.label
    if not node.children:
        # num leaf: .val already set from lexval
        pass
    elif label == "F(E)":
        node.val = node.children[0].val
    elif "+" in label:
        node.val = node.children[0].val + node.children[1].val
    elif "-" in label:
        node.val = node.children[0].val - node.children[1].val
    elif "*" in label:
        node.val = node.children[0].val * node.children[1].val
    elif "/" in label:
        node.val = node.children[0].val / node.children[1].val

    order_log.append(f"{label}.val = {node.val}")


class TreeDrawer:
    """Dibuja el árbol de derivación con atributos en el canvas"""
    def __init__(self, canvas, mono_font):
        self.canvas    = canvas
        self.mono_font = mono_font
        self.R         = 32   # node radius
        self.H_GAP     = 90   # horizontal space per leaf
        self.V_GAP     = 90   # vertical distance between levels
        self.positions = {}

    # --- layout -----------------------------------------------------------

    def _leaf_count(self, node):
        if not node.children:
            return 1
        return sum(self._leaf_count(c) for c in node.children)

    def _assign_positions(self, node, x_start, y):
        """Top-down, leaf-count-weighted layout. x_start is the left edge of
        the horizontal band allocated to this subtree."""
        leaves = self._leaf_count(node)
        cx = x_start + leaves * self.H_GAP / 2
        self.positions[id(node)] = (cx, y)

        cur = x_start
        for child in node.children:
            self._assign_positions(child, cur, y + self.V_GAP)
            cur += self._leaf_count(child) * self.H_GAP

    # --- drawing ----------------------------------------------------------

    def draw_tree(self, node):
        self.canvas.delete("all")
        self.positions.clear()

        leaves      = self._leaf_count(node)
        tree_width  = leaves * self.H_GAP
        canvas_w    = self.canvas.winfo_width() or 800
        x_start     = max(self.R + 10, (canvas_w - tree_width) / 2)

        self._assign_positions(node, x_start, self.R + 20)
        self._draw_edges(node)   # edges first so nodes paint over them
        self._draw_nodes(node)

        # update scroll region
        all_y = [p[1] for p in self.positions.values()]
        self.canvas.config(scrollregion=(0, 0, canvas_w, max(all_y) + self.R + 20))

    def _draw_edges(self, node):
        x, y = self.positions[id(node)]
        for child in node.children:
            cx, cy = self.positions[id(child)]
            self.canvas.create_line(
                x, y + self.R, cx, cy - self.R,
                fill="#065f46", width=2, tags="edge"
            )
            self._draw_edges(child)

    def _draw_nodes(self, node):
        x, y = self.positions[id(node)]
        color = "#d1fae5" if node.children else "#ecfdf5"

        self.canvas.create_oval(
            x - self.R, y - self.R, x + self.R, y + self.R,
            fill=color, outline="#065f46", width=2, tags="node"
        )
        self.canvas.create_text(
            x, y - 9, text=node.label,
            font=("Helvetica", 9, "bold"), fill="#064e3b", tags="text"
        )
        self.canvas.create_text(
            x, y + 9, text=f"val={node.val}",
            font=("Helvetica", 8), fill="#047857", tags="text"
        )
        for child in node.children:
            self._draw_nodes(child)


class GrammarGUI:
    """Interfaz gráfica para el análisis sintáctico y evaluación de atributos"""
    def __init__(self, root):
        self.root = root
        self.root.title("Attribute Grammar — Arithmetic Expressions")
        self.root.geometry("1200x800")

        self._setup_styles()
        self._crear_interfaz()
        self.expr_entry.focus()

    def _setup_styles(self):
        self.color_principal  = '#064e3b'
        self.color_secundario = '#065f46'
        self.color_acento     = '#047857'
        self.color_exito      = '#10b981'
        self.color_error      = '#ef4444'
        self.color_info       = '#059669'
        self.color_fondo      = '#ecfdf5'

        self.root.configure(bg='#f0fdf4')
        self.fuente_titulo    = tkFont.Font(family="Helvetica", size=16, weight="bold")
        self.fuente_subtitulo = tkFont.Font(family="Helvetica", size=12, weight="bold")
        self.fuente_normal    = tkFont.Font(family="Helvetica", size=10)
        self.fuente_mono      = tkFont.Font(family="Courier New", size=10)

    def _crear_interfaz(self):
        # ===== HEADER =====
        marco_superior = tk.Frame(self.root, bg=self.color_principal)
        marco_superior.pack(side=tk.TOP, fill=tk.X)

        tk.Label(
            marco_superior,
            text="🌳 Attribute Grammar — Arithmetic Expressions 🌳",
            font=self.fuente_titulo,
            bg=self.color_principal,
            fg='#ecf0f1',
            pady=8
        ).pack()

        tk.Label(
            marco_superior,
            text="E → T (('+' | '-') T)*      |      T → F (('*' | '/') F)*      |      F → '(' E ')' | num",
            font=self.fuente_normal,
            bg=self.color_secundario,
            fg='#ecf0f1',
            pady=6
        ).pack(fill=tk.X)

        tk.Label(
            marco_superior,
            text="Enter an arithmetic expression and press Enter or click Evaluate.",
            font=tkFont.Font(family="Helvetica", size=9),
            bg=self.color_principal,
            fg='#6ee7b7',
            pady=4
        ).pack()

        # ===== INPUT AREA =====
        marco_entrada = tk.Frame(self.root, bg='#f0fdf4', relief=tk.SUNKEN, bd=1)
        marco_entrada.pack(side=tk.TOP, fill=tk.X, padx=15, pady=(15, 10))

        tk.Label(
            marco_entrada,
            text="Expression:",
            font=self.fuente_normal,
            bg='#f0fdf4',
            fg=self.color_principal,
            anchor=tk.W
        ).pack(fill=tk.X, padx=15, pady=(12, 5))

        marco_input = tk.Frame(marco_entrada, bg='#f0fdf4')
        marco_input.pack(fill=tk.X, padx=15, pady=(0, 10))

        self.expr_var = tk.StringVar(value="3 + 5 * 2")
        self.expr_entry = tk.Entry(
            marco_input,
            textvariable=self.expr_var,
            font=self.fuente_mono,
            width=50,
            relief=tk.SOLID,
            bd=1,
            bg='#d1fae5',
            fg=self.color_principal,
            insertbackground=self.color_acento
        )
        self.expr_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.expr_entry.bind('<Return>', lambda e: self.evaluate())

        tk.Button(
            marco_input,
            text="▶  Evaluate",
            font=self.fuente_normal,
            bg=self.color_info,
            fg='white',
            relief=tk.FLAT,
            padx=20,
            pady=5,
            cursor='hand2',
            command=self.evaluate,
            activebackground='#2980b9',
            activeforeground='white'
        ).pack(side=tk.LEFT, padx=(0, 5))

        tk.Button(
            marco_input,
            text="🔄  Clear",
            font=self.fuente_normal,
            bg='#95a5a6',
            fg='white',
            relief=tk.FLAT,
            padx=15,
            pady=5,
            cursor='hand2',
            command=self.clear_all,
            activebackground='#6b7280',
            activeforeground='white'
        ).pack(side=tk.LEFT)

        # ===== EXAMPLE BUTTONS =====
        marco_ejemplos = tk.Frame(self.root, bg='#f0fdf4')
        marco_ejemplos.pack(fill=tk.X, padx=15, pady=(0, 10))

        for texto, expr in [
            ("Example: 3 + 5 * 2", "3 + 5 * 2"),
            ("Example: (4 + 2) * 3 - 6 / 2", "(4 + 2) * 3 - 6 / 2"),
            ("Example: 10 / 2 + 3 * 4", "10 / 2 + 3 * 4"),
        ]:
            tk.Button(
                marco_ejemplos,
                text=texto,
                font=self.fuente_normal,
                bg='#d1fae5',
                fg=self.color_principal,
                relief=tk.FLAT,
                padx=10,
                pady=3,
                cursor='hand2',
                command=lambda e=expr: self.expr_var.set(e),
                activebackground='#a7f3d0',
                activeforeground=self.color_principal
            ).pack(side=tk.LEFT, padx=2)

        # ===== MAIN CONTENT =====
        marco_contenido = tk.Frame(self.root, bg='#f0fdf4')
        marco_contenido.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))

        # --- Left column: result + eval order ---
        marco_izq = tk.Frame(marco_contenido, bg='#f0fdf4', relief=tk.SOLID, bd=1, width=350)
        marco_izq.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 10))

        encabezado_izq = tk.Frame(marco_izq, bg=self.color_acento)
        encabezado_izq.pack(fill=tk.X)
        tk.Label(
            encabezado_izq,
            text="📋 Evaluation Order (Bottom-up)",
            font=self.fuente_subtitulo,
            bg=self.color_acento,
            fg='white',
            padx=10,
            pady=8
        ).pack(fill=tk.X)

        marco_resultado = tk.Frame(marco_izq, bg=self.color_fondo)
        marco_resultado.pack(fill=tk.X, padx=10, pady=10)

        tk.Label(
            marco_resultado,
            text="Result:",
            font=self.fuente_normal,
            bg=self.color_fondo,
            fg=self.color_principal,
            anchor=tk.W
        ).pack(fill=tk.X, pady=(5, 0))

        self.result_label = tk.Label(
            marco_resultado,
            text="Waiting for input...",
            font=tkFont.Font(family="Helvetica", size=11, weight="bold"),
            bg=self.color_fondo,
            fg=self.color_principal,
            wraplength=280,
            justify=tk.LEFT,
            anchor=tk.W
        )
        self.result_label.pack(fill=tk.X, padx=5, pady=(5, 10))

        tk.Label(
            marco_izq,
            text="Evaluation steps:",
            font=self.fuente_normal,
            bg='#f0fdf4',
            fg=self.color_principal,
            anchor=tk.W
        ).pack(fill=tk.X, padx=10, pady=(10, 5))

        self.eval_text = scrolledtext.ScrolledText(
            marco_izq,
            font=self.fuente_mono,
            height=25,
            width=40,
            bg=self.color_fondo,
            relief=tk.FLAT,
            bd=0,
            fg=self.color_principal
        )
        self.eval_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # --- Right column: parse tree ---
        marco_der = tk.Frame(marco_contenido, bg='#f0fdf4', relief=tk.SOLID, bd=1)
        marco_der.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        encabezado_der = tk.Frame(marco_der, bg=self.color_acento)
        encabezado_der.pack(fill=tk.X)
        tk.Label(
            encabezado_der,
            text="🌳 Parse Tree with Attributes",
            font=self.fuente_subtitulo,
            bg=self.color_acento,
            fg='white',
            padx=10,
            pady=8
        ).pack(fill=tk.X)

        canvas_frame = tk.Frame(marco_der, bg='#f0fdf4')
        canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        canvas_frame.rowconfigure(0, weight=1)
        canvas_frame.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(canvas_frame, bg=self.color_fondo, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")

        scrollbar = tk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.canvas.config(yscrollcommand=scrollbar.set)

        self.tree_drawer = TreeDrawer(self.canvas, self.fuente_mono)

    def evaluate(self):
        expr = self.expr_var.get().strip()
        if not expr:
            messagebox.showwarning("Input Error", "Please enter an expression.")
            return

        self.eval_text.config(state=tk.NORMAL)
        self.eval_text.delete(1.0, tk.END)

        try:
            parser = Parser(expr)
            tree = parser.parse()

            order_log = []
            evaluate(tree, order_log)

            self.tree_drawer.draw_tree(tree)

            eval_str = "\n".join(f"Step {i:2d}: {entry}" for i, entry in enumerate(order_log, 1))
            self.eval_text.insert(tk.END, eval_str)

            self.result_label.config(
                text=f"✓  E.val = {tree.val}",
                fg=self.color_exito,
                font=tkFont.Font(family="Helvetica", size=11, weight="bold")
            )

        except Exception as e:
            messagebox.showerror("Parse Error", f"Error parsing expression:\n{str(e)}")
            self.result_label.config(
                text="✗  Parse error",
                fg=self.color_error,
                font=tkFont.Font(family="Helvetica", size=11, weight="bold")
            )
        finally:
            self.eval_text.config(state=tk.DISABLED)

    def clear_all(self):
        self.expr_var.set("")
        self.canvas.delete("all")
        self.eval_text.config(state=tk.NORMAL)
        self.eval_text.delete(1.0, tk.END)
        self.eval_text.config(state=tk.DISABLED)
        self.result_label.config(text="Waiting for input...", fg=self.color_principal)
        self.expr_entry.focus()


def main():
    root = tk.Tk()
    app = GrammarGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
