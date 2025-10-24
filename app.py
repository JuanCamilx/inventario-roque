from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from flask_sqlalchemy import SQLAlchemy
from datetime import date
import hashlib

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/inventario'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'clave_segura_dashboard'

db = SQLAlchemy(app)

# ---------- MODELOS ----------
class Rol(db.Model):
    __tablename__ = 'roles'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(45), nullable=False)

class Usuario(db.Model):
    __tablename__ = 'usuarios'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255))
    clave = db.Column(db.String(255), nullable=False)
    rol_id = db.Column(db.Integer, db.ForeignKey('roles.id'), nullable=False)
    rol = db.relationship('Rol', backref='usuarios')

    def check_password(self, plain_password):
        return self.clave == hashlib.md5(plain_password.encode()).hexdigest()

class Producto(db.Model):
    __tablename__ = 'productos'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150), nullable=False)
    categoria = db.Column(db.String(100))
    stock = db.Column(db.Integer, default=0)
    precio = db.Column(db.Float, default=0.0)

class Proveedor(db.Model):
    __tablename__ = 'proveedores'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150), nullable=False)
    contacto = db.Column(db.String(150))

class Entrada(db.Model):
    __tablename__ = 'entradas'
    id = db.Column(db.Integer, primary_key=True)
    producto_id = db.Column(db.Integer, db.ForeignKey('productos.id'), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    fecha = db.Column(db.Date, default=date.today)
    producto = db.relationship('Producto', backref='entradas')

class Salida(db.Model):
    __tablename__ = 'salidas'
    id = db.Column(db.Integer, primary_key=True)
    producto_id = db.Column(db.Integer, db.ForeignKey('productos.id'), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    fecha = db.Column(db.Date, default=date.today)
    producto = db.relationship('Producto', backref='salidas')

# ---------- SESIÓN ----------
@app.before_request
def load_user():
    g.user = None
    if 'user_id' in session:
        g.user = Usuario.query.get(session['user_id'])

# ---------- LOGIN ----------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        nombre = request.form['nombre']
        clave = request.form['clave']
        user = Usuario.query.filter_by(nombre=nombre).first()
        if user and user.check_password(clave):
            session['user_id'] = user.id
            flash(f'Bienvenido {user.nombre}', 'success')
            return redirect(url_for('dashboard'))
        flash('Credenciales incorrectas', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Sesión cerrada correctamente', 'info')
    return redirect(url_for('login'))

# ---------- DASHBOARD ----------
@app.route('/')
@app.route('/dashboard')
def dashboard():
    if not g.user:
        return redirect(url_for('login'))

    stats = {
        'productos': Producto.query.count(),
        'proveedores': Proveedor.query.count(),
        'entradas': Entrada.query.count(),
        'salidas': Salida.query.count()
    }

    # Datos del gráfico (solo para admin)
    productos = Producto.query.order_by(Producto.stock.desc()).limit(5).all()
    labels = [p.nombre for p in productos]
    data = [p.stock for p in productos]

    if g.user.rol_id == 1:
        return render_template('dashboard_admin.html', stats=stats, labels=labels, data=data)
    else:
        return render_template('dashboard_empleado.html', stats=stats)

# ---------- USUARIOS (solo admin) ----------
@app.route('/usuarios')
def usuarios():
    if not g.user or g.user.rol_id != 1:
        flash('No autorizado', 'danger')
        return redirect(url_for('dashboard'))
    usuarios = Usuario.query.all()
    return render_template('usuarios.html', usuarios=usuarios)

@app.route('/usuarios/editar/<int:id>', methods=['GET', 'POST'])
def editar_usuario(id):
    if not g.user or g.user.rol_id != 1:
        flash('No autorizado', 'danger')
        return redirect(url_for('usuarios'))
    u = Usuario.query.get_or_404(id)
    if request.method == 'POST':
        u.nombre = request.form['nombre']
        u.email = request.form['email']
        u.rol_id = int(request.form['rol_id'])
        db.session.commit()
        flash('Usuario actualizado', 'success')
        return redirect(url_for('usuarios'))
    roles = Rol.query.all()
    return render_template('editar_usuario.html', usuario=u, roles=roles)

@app.route('/usuarios/eliminar/<int:id>', methods=['POST'])
def eliminar_usuario(id):
    if not g.user or g.user.rol_id != 1:
        flash('No autorizado', 'danger')
        return redirect(url_for('dashboard'))
    u = Usuario.query.get_or_404(id)
    db.session.delete(u)
    db.session.commit()
    flash('Usuario eliminado', 'info')
    return redirect(url_for('usuarios'))

# ---------- PRODUCTOS ----------
@app.route('/productos')
def productos():
    if not g.user:
        return redirect(url_for('login'))
    productos = Producto.query.all()
    return render_template('productos.html', productos=productos)

@app.route('/productos/nuevo', methods=['GET', 'POST'])
def nuevo_producto():
    if not g.user or g.user.rol_id != 1:
        flash('Solo el administrador puede agregar productos', 'danger')
        return redirect(url_for('productos'))
    if request.method == 'POST':
        nombre = request.form['nombre']
        categoria = request.form['categoria']
        stock = int(request.form['stock'])
        precio = float(request.form['precio'])
        p = Producto(nombre=nombre, categoria=categoria, stock=stock, precio=precio)
        db.session.add(p)
        db.session.commit()
        flash('Producto agregado correctamente', 'success')
        return redirect(url_for('productos'))
    return render_template('nuevo_producto.html')

@app.route('/productos/eliminar/<int:id>', methods=['POST'])
def eliminar_producto(id):
    if not g.user or g.user.rol_id != 1:
        flash('Solo el administrador puede eliminar productos', 'danger')
        return redirect(url_for('productos'))
    p = Producto.query.get_or_404(id)
    db.session.delete(p)
    db.session.commit()
    flash('Producto eliminado', 'info')
    return redirect(url_for('productos'))

# ---------- PROVEEDORES (solo admin) ----------
@app.route('/proveedores')
def proveedores():
    if not g.user:
        return redirect(url_for('login'))
    # Solo administradores pueden ver proveedores
    if g.user.rol_id != 1:
        flash('No tienes permisos para acceder a esta sección', 'danger')
        return redirect(url_for('dashboard'))
    
    proveedores = Proveedor.query.all()
    return render_template('proveedores.html', proveedores=proveedores)

@app.route('/proveedores/nuevo', methods=['GET', 'POST'])
def nuevo_proveedor():
    if not g.user or g.user.rol_id != 1:
        flash('Solo el administrador puede agregar proveedores', 'danger')
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        nombre = request.form['nombre']
        contacto = request.form['contacto']
        prov = Proveedor(nombre=nombre, contacto=contacto)
        db.session.add(prov)
        db.session.commit()
        flash('Proveedor agregado correctamente', 'success')
        return redirect(url_for('proveedores'))
    return render_template('nuevo_proveedor.html')

# ---------- ENTRADAS ----------
@app.route('/entradas', methods=['GET', 'POST'])
def entradas():
    if not g.user:
        return redirect(url_for('login'))
    if request.method == 'POST':
        producto_id = int(request.form['producto_id'])
        cantidad = int(request.form['cantidad'])
        entrada = Entrada(producto_id=producto_id, cantidad=cantidad)
        producto = Producto.query.get(producto_id)
        producto.stock += cantidad
        db.session.add(entrada)
        db.session.commit()
        flash('Entrada registrada correctamente', 'success')
        return redirect(url_for('entradas'))
    entradas = Entrada.query.order_by(Entrada.fecha.desc()).all()
    productos = Producto.query.all()
    return render_template('entradas.html', entradas=entradas, productos=productos)

# ---------- SALIDAS ----------
@app.route('/salidas', methods=['GET', 'POST'])
def salidas():
    if not g.user:
        return redirect(url_for('login'))
    if request.method == 'POST':
        producto_id = int(request.form['producto_id'])
        cantidad = int(request.form['cantidad'])
        producto = Producto.query.get(producto_id)
        if cantidad > producto.stock:
            flash('No hay suficiente stock disponible', 'danger')
            return redirect(url_for('salidas'))
        salida = Salida(producto_id=producto_id, cantidad=cantidad)
        producto.stock -= cantidad
        db.session.add(salida)
        db.session.commit()
        flash('Salida registrada correctamente', 'success')
        return redirect(url_for('salidas'))
    salidas = Salida.query.order_by(Salida.fecha.desc()).all()
    productos = Producto.query.all()
    return render_template('salidas.html', salidas=salidas, productos=productos)

if __name__ == '__main__':
    app.run(debug=True)