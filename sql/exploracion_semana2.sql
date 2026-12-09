-- Exploración de la base de Odoo (lab_odoo) — Semana 2
-- Conexión: localhost:5433, base lab_odoo, usuario odoo.
-- Regla: estas consultas solo LEEN. La base de Odoo nunca se modifica por fuera de Odoo o su API.


-- 1. ¿Cuántos objetos tiene la base? (resultado: 497 = 492 tablas + 5 vistas)
SELECT table_type, count(*)
FROM information_schema.tables
WHERE table_schema = 'public'
GROUP BY table_type;


-- 2. ¿Con qué tablas se relaciona una tabla? (claves foráneas que salen de ella)
--    Cambia 'sale_order' por la tabla que quieras explorar (por ejemplo 'sale_order_line').
SELECT kcu.column_name AS columna,
       ccu.table_name  AS tabla_destino
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_name = kcu.constraint_name
 AND tc.table_schema   = kcu.table_schema
JOIN information_schema.constraint_column_usage ccu
  ON ccu.constraint_name = tc.constraint_name
 AND ccu.table_schema    = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
  AND tc.table_name = 'sale_order'
ORDER BY columna;


-- 3. Cadena de una compra: pedido -> movimientos -> stock
SELECT name, state, amount_untaxed, amount_tax, amount_total FROM purchase_order ORDER BY id;

SELECT reference, product_uom_qty, state, date FROM stock_move ORDER BY id DESC LIMIT 20;


-- 4. Stock actual con nombres legibles.
--    Los nombres de producto son traducibles y se guardan como JSON por idioma: se leen con ->>.
SELECT COALESCE(pt.name->>'es_419', pt.name->>'en_US') AS producto,
       sl.complete_name AS ubicacion,
       sq.quantity
FROM stock_quant sq
JOIN product_product  pp ON pp.id = sq.product_id
JOIN product_template pt ON pt.id = pp.product_tmpl_id
JOIN stock_location   sl ON sl.id = sq.location_id
WHERE sq.quantity > 0
ORDER BY ubicacion, producto;


-- 5. ¿A qué almacén llegó o de dónde salió cada recepción y entrega?
SELECT sp.name AS documento, sp.origin AS pedido, sp.state, sl.complete_name AS destino
FROM stock_picking sp
JOIN stock_location sl ON sl.id = sp.location_dest_id
ORDER BY sp.id;


-- 6. Ventas generadas por mes (date_order está en UTC)
SELECT to_char(date_order, 'YYYY-MM') AS mes,
       count(*) AS ventas,
       round(sum(amount_untaxed)::numeric, 2) AS total_sin_impuestos,
       round((sum(amount_untaxed) / count(*))::numeric, 2) AS ticket_promedio
FROM sale_order
WHERE client_order_ref LIKE 'SEED-V-%'
GROUP BY 1
ORDER BY 1;


-- 7. Entregas por estado (done = entregada; confirmed/waiting = pendiente o backorder)
SELECT sp.state, count(*) AS entregas
FROM stock_picking sp
JOIN stock_picking_type spt ON spt.id = sp.picking_type_id
WHERE spt.code = 'outgoing'
GROUP BY sp.state;


-- 8. Facturas de cliente por estado contable y de pago
--    state: draft / posted / cancel.  payment_state: not_paid / partial / paid.
SELECT state, payment_state, count(*) AS facturas
FROM account_move
WHERE move_type = 'out_invoice'
GROUP BY state, payment_state;
