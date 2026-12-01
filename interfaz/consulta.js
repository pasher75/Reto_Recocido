"use strict";

const nombres = ["Límite de cedencia", "Resistencia a la tracción", "Alargamiento"];
const unidades = ["MPa", "MPa", "%"];
const elemento = id => document.getElementById(id);
const numero = n => n.toLocaleString("es-MX", {maximumFractionDigits: 2});
const base = biblioteca.recetas.find(receta => receta.id === biblioteca.base);
let trazos = [];

function buscar(limites) {
    let mejor = null;
    const evaluadas = [];
    for (const receta of biblioteca.recetas) {
        let peor = null;
        for (const limite of limites) {
            const extremo = receta.propiedades[limite.nombre][limite.lado];
            const margen = (limite.lado === 0 ? 1 : -1) * (extremo.valor - limite.valor);
            const normalizado = margen / biblioteca.sigma[limite.i];
            if (!peor || normalizado < peor.normalizado) {
                peor = {limite, extremo, margen, normalizado};
            }
        }
        const cumple = peor.normalizado >= 0;
        const candidato = {receta, peor, cumple};
        evaluadas.push(candidato);
        if (!mejor || comparar(candidato, mejor) < 0) mejor = candidato;
    }
    const anteriores = evaluadas.filter(c => c.receta.liberacion_h < mejor.receta.liberacion_h && !c.cumple);
    anteriores.sort((a, b) => b.receta.liberacion_h - a.receta.liberacion_h || comparar(a, b));
    mejor.anterior = anteriores[0];
    return mejor;
}

function comparar(a, b) {
    if (a.cumple !== b.cumple) return a.cumple ? -1 : 1;
    const tiempo = a.receta.liberacion_h - b.receta.liberacion_h;
    const margen = b.peor.normalizado - a.peor.normalizado;
    const orden = a.cumple ? tiempo || margen : margen || tiempo;
    return orden || a.receta.id.localeCompare(b.receta.id);
}

function fila(tabla, valores) {
    const tr = tabla.insertRow();
    for (const valor of valores) tr.insertCell().textContent = valor;
}

function dibujar() {
    if (!trazos.length) return;
    const canvas = elemento("curvas");
    const w = canvas.clientWidth, h = canvas.clientHeight;
    const escala = window.devicePixelRatio || 1;
    canvas.width = Math.round(w * escala);
    canvas.height = Math.round(h * escala);
    const ctx = canvas.getContext("2d");
    ctx.scale(escala, escala);
    const xmax = Math.ceil(Math.max(...trazos.map(s => s.h.at(-1))) / 5) * 5;
    const ymax = 1000;
    const px = t => 48 + (w - 66) * t / xmax;
    const py = t => h - 38 - (h - 67) * t / ymax;
    ctx.font = "14px Segoe UI, sans-serif";
    ctx.fillStyle = "#22332b";
    ctx.fillText("Temperatura (°C)", 2, 18);
    ctx.fillText("Tiempo (h)", w / 2 - 28, h - 1);
    for (let t = 0; t <= ymax; t += 200) {
        ctx.fillText(String(t), 5, py(t) + 5);
        ctx.fillStyle = "#e2e6e3"; ctx.fillRect(px(0), py(t), w - 66, 1);
        ctx.fillStyle = "#22332b";
    }
    for (let t = 0; t <= xmax; t += xmax / 5) ctx.fillText(numero(t), px(t) - 7, h - 16);
    for (const serie of trazos) {
        ctx.beginPath();
        ctx.strokeStyle = serie.color;
        ctx.lineWidth = 2;
        ctx.setLineDash(serie.guion);
        serie.h.forEach((t, i) => i ? ctx.lineTo(px(t), py(serie.y[i])) : ctx.moveTo(px(t), py(serie.y[i])));
        ctx.stroke();
    }
}

function presentar(seleccion, limites) {
    const {receta, peor, cumple} = seleccion;
    const [rampa, cima, meseta, descenso] = receta.fases;
    const enfriar = rampa + meseta;
    const {limite, extremo} = peor;
    elemento("resultado").hidden = false;
    elemento("resultado").dataset.receta = receta.id;
    elemento("mensaje").textContent = cumple ? "Receta de menor duración entre las evaluadas que cumplen." :
        "Ninguna receta cumple todos los límites. Se muestra la alternativa más cercana.";
    elemento("duracion").textContent = "Tiempo hasta liberación: " + numero(receta.liberacion_h) +
        " h · Referencia: " + numero(base.liberacion_h) + " h · Ahorro modelado: " +
        numero(base.liberacion_h - receta.liberacion_h) + " h.";
    const fases = elemento("fases");
    fases.replaceChildren();
    fila(fases, ["Calentamiento", "0 – " + rampa, "Rampa de 25 a " + cima + " °C"]);
    fila(fases, ["Permanencia", rampa + " – " + enfriar, cima + " °C durante " + meseta + " h"]);
    fila(fases, ["Enfriamiento", enfriar + " – " + numero(receta.liberacion_h),
        "Descenso programado a 25 °C en " + descenso + " h. Liberar cuando toda la carga alcance ≤ " +
        biblioteca.liberacion_C + " °C."]);
    const evidencia = biblioteca.evidencia + " · SAE 1010 · Modelo " + biblioteca.version;
    elemento("fuenteGrafica").textContent = evidencia + " · " + biblioteca.fronteras + ".";
    elemento("fuentePropiedades").textContent = evidencia + " · Intervalos de los escenarios evaluados." +
        (receta.estado_en_dominio ? "" : " Parte de la carga excede los estados de las probetas sintéticas.");
    const tabla = elemento("predicciones");
    tabla.replaceChildren();
    biblioteca.propiedades.forEach((nombre, i) => {
        const rango = receta.propiedades[nombre].map(e => numero(e.valor)).join(" – ");
        const pedido = limites.filter(l => l.i === i).map(l => (l.lado ? "≤ " : "≥ ") + numero(l.valor)).join(" y ");
        fila(tabla, [nombres[i] + " (" + unidades[i] + ")", pedido || "Libre", rango]);
    });
    elemento("limitante").textContent = "Límite " + (limite.lado ? "máximo" : "mínimo") + " de " +
        nombres[limite.i].toLowerCase() + " · " + (cumple ? "Margen: " : "Déficit: ") +
        numero(Math.abs(peor.margen)) + " " + unidades[limite.i] + " · Rollo " + extremo.rollo +
        " desde la base, radio " + numero(extremo.r) + " m y altura local " + numero(extremo.z) + " m.";
    if (cumple && seleccion.anterior) {
        const anterior = seleccion.anterior;
        const p = anterior.peor;
        elemento("limitante").textContent += " Al acortar a " + numero(anterior.receta.liberacion_h) +
            " h, la alternativa anterior incumple " + nombres[p.limite.i].toLowerCase() +
            " por " + numero(-p.margen) + " " + unidades[p.limite.i] + " en el rollo " + p.extremo.rollo +
            " (r = " + numero(p.extremo.r) + " m, z = " + numero(p.extremo.z) + " m).";
    }
    const ref = base.propiedades[limite.nombre][limite.lado];
    trazos = [
        {nombre:"Consigna propuesta", color:"#843416", guion:[], h:receta.h, y:receta.orden},
        {nombre:"Gas del escenario", color:"#846813", guion:[3, 4], h:receta.h, y:receta.gas},
        {nombre:"Acero limitante propuesto", color:"#005f51", guion:[], h:receta.h, y:extremo.acero},
        {nombre:"Consigna de referencia", color:"#566487", guion:[7, 4], h:base.h, y:base.orden},
        {nombre:"Acero limitante de referencia", color:"#493b80", guion:[2, 4], h:base.h, y:ref.acero}
    ];
    elemento("leyenda").replaceChildren();
    for (const serie of trazos) {
        const texto = document.createElement("span");
        texto.style.color = serie.color;
        texto.textContent = "━ " + serie.nombre + "  ";
        elemento("leyenda").append(texto);
    }
    dibujar();
}

function consultar(evento) {
    evento.preventDefault();
    elemento("resultado").hidden = true;
    delete elemento("resultado").dataset.receta;
    const limites = [];
    for (const [i, nombre] of biblioteca.propiedades.entries()) {
        const par = [];
        for (const lado of [0, 1]) {
            const input = elemento(nombre + lado);
            if (input.value === "") continue;
            const valor = input.valueAsNumber;
            par[lado] = valor;
            limites.push({nombre, lado, valor, i});
        }
        if (par[0] > par[1]) {
            elemento("mensaje").textContent = nombres[i] + ": el mínimo supera al máximo.";
            return;
        }
        const [min, max] = biblioteca.dominio[i];
        if (par[0] > max || par[1] < min) {
            elemento("mensaje").textContent = nombres[i] + ": objetivo fuera del intervalo observado (" +
                numero(min) + " – " + numero(max) + " " + unidades[i] +
                "). Se necesitan ensayos de tracción vinculados a tratamientos que alcancen este intervalo.";
            return;
        }
    }
    if (!limites.length) {
        elemento("mensaje").textContent = "Introduzca al menos un límite.";
        return;
    }
    presentar(buscar(limites), limites);
}

elemento("carga").textContent = "Tres rollos idénticos · Lámina de 3.49 mm · Reducción supuesta del 50 % · " +
    biblioteca.evidencia + ".";
biblioteca.propiedades.forEach((nombre, i) => {
    const tr = elemento("entradas").insertRow();
    tr.insertCell().textContent = nombres[i] + " (" + unidades[i] + ")";
    for (const lado of [0, 1]) {
        const input = document.createElement("input");
        input.type = "number"; input.step = "any"; input.id = nombre + lado;
        input.setAttribute("aria-label", nombres[i] + (lado ? " máximo" : " mínimo"));
        tr.insertCell().append(input);
    }
});
elemento("busqueda").addEventListener("submit", consultar);
elemento("busqueda").addEventListener("input", () => {
    elemento("resultado").hidden = true;
    elemento("mensaje").textContent = "";
});
window.addEventListener("resize", () => { if (!elemento("resultado").hidden) dibujar(); });

