"use strict";

const nombres = ["Límite de cedencia", "Resistencia a la tracción", "Alargamiento"];
const unidades = ["MPa", "MPa", "%"];
const elemento = id => document.getElementById(id);
const numero = n => n.toLocaleString("es-MX", {maximumFractionDigits: 2});
const base = biblioteca.recetas.find(receta => receta.id === biblioteca.base);
let trazos = [];

function buscar(limites) {
    const fuera = limites.filter(l => l.lado === 0 ? l.valor > biblioteca.alcance_ley[l.i][1] :
        l.valor < biblioteca.alcance_ley[l.i][0]);
    let mejor = null;
    const evaluadas = [];
    for (const receta of biblioteca.recetas) {
        const detalles = [];
        for (const limite of limites) {
            const extremo = receta.propiedades[limite.nombre][limite.lado];
            const margen = (limite.lado === 0 ? 1 : -1) * (extremo.valor - limite.valor);
            const normalizado = margen / biblioteca.sigma[limite.i];
            detalles.push({limite, extremo, margen, normalizado});
        }
        const peor = detalles.reduce((a, b) => a.normalizado <= b.normalizado ? a : b);
        const cumple = !fuera.length && receta.estado_en_dominio && peor.margen >= 0;
        const candidato = {receta, peor, cumple, detalles};
        evaluadas.push(candidato);
        if (!mejor || comparar(candidato, mejor) < 0) mejor = candidato;
    }
    const anteriores = evaluadas.filter(c => c.receta.liberacion_h < mejor.receta.liberacion_h && !c.cumple);
    anteriores.sort((a, b) => b.receta.liberacion_h - a.receta.liberacion_h || comparar(a, b));
    mejor.anterior = anteriores[0];
    mejor.fuera = fuera;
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

function rangosDeAjuste(receta) {
    const tabla = elemento("rangos");
    tabla.replaceChildren();
    biblioteca.propiedades.forEach((nombre, i) => {
        const pred = receta ? receta.propiedades[nombre].map(v => numero(v.valor)).join(" – ") : "—";
        fila(tabla, [nombres[i] + " (" + unidades[i] + ")", biblioteca.dominio[i].map(numero).join(" – "), pred]);
    });
}

function mostrarOrigen() {
    const ref = biblioteca.referencia_publicada;
    const titulo = biblioteca.evidencia === "Datos sintéticos" ? "Intervalo de las probetas sintéticas" : "Intervalo de las probetas de ajuste";
    elemento("explicacionAjuste").textContent = titulo + ". Los extremos se calculan con los lotes de ajuste. Cada pedido define sus propios límites.";
    rangosDeAjuste(null);
    elemento("condiciones").textContent = "Probetas publicadas de " + numero(ref.espesor_mm) + " mm con reducción del " +
        numero(ref.reduccion_pct) + " %. Las seis probetas recocidas tuvieron una permanencia de " +
        ref.permanencia_recocido_h + " h. " + ref.enfriamiento_recocido + ". Sin reportar: " + ref.sin_reportar.join(", ") + ".";
    for (const [temperatura, cedencia, traccion, elongacion] of ref.probetas) {
        fila(elemento("publicadas"), [temperatura === null ? "Laminada en frío" : temperatura + " °C", cedencia, traccion, elongacion]);
    }
    elemento("fuentePublicada").textContent = ref.fuente;
    elemento("fuentePublicada").href = ref.url;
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
        ctx.lineWidth = serie.grosor;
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
    rangosDeAjuste(receta);
    elemento("programa").textContent = (cumple ? "Programa propuesto · " : "Programa comparado · ") + receta.id;
    elemento("mensaje").textContent = cumple ? "Receta de menor duración entre las evaluadas que cumplen." :
        "Ninguna receta respaldada por el ajuste cumple todos los límites. Comparación más cercana.";
    const fuera = seleccion.fuera;
    if (fuera.length) {
        elemento("mensaje").textContent = "Objetivo fuera del alcance de la ley mecánica (" + biblioteca.evidencia + "): " +
            fuera.map(l => nombres[l.i] + " (" + biblioteca.alcance_ley[l.i].map(numero).join(" – ") + " " + unidades[l.i] + ")").join(", ") +
            ". Para determinar si el proceso puede alcanzarlo se necesitan ensayos. Comparación más cercana.";
    }
    elemento("duracion").textContent = "Tiempo hasta liberación: " + numero(receta.liberacion_h) +
        " h · Referencia: " + numero(base.liberacion_h) + " h." +
        (cumple ? " Ahorro hasta liberación: " + numero(base.liberacion_h - receta.liberacion_h) + " h." : "") +
        " Liberación a " + biblioteca.liberacion_C + " °C · factor radiativo interior " + numero(biblioteca.f_rad_interior) + ".";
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
        (receta.estado_en_dominio ? "" : " Extrapolación: parte de la carga queda fuera de los estados de las probetas de ajuste. Se necesitan ensayos en esas condiciones.");
    const sinCobertura = limites.filter(l => l.lado === 0 ? l.valor > biblioteca.dominio[l.i][1] :
        l.valor < biblioteca.dominio[l.i][0]);
    elemento("cobertura").textContent = sinCobertura.length ? "Ninguna probeta de ajuste alcanzó el intervalo solicitado de " +
        sinCobertura.map(l => nombres[l.i].toLowerCase()).join(", ") + ". Consulte los intervalos y los ensayos publicados en «Origen de los valores»." : "";
    const tabla = elemento("predicciones");
    tabla.replaceChildren();
    biblioteca.propiedades.forEach((nombre, i) => {
        const rango = receta.propiedades[nombre].map(e => numero(e.valor)).join(" – ");
        const pedido = limites.filter(l => l.i === i).map(l => (l.lado ? "≤ " : "≥ ") + numero(l.valor)).join(" y ");
        const acotada = seleccion.detalles.filter(d => d.limite.nombre === nombre);
        const estado = acotada.some(d => d.margen < 0) ? "Fuera de límites" : "Dentro de límites";
        fila(tabla, [nombres[i] + " (" + unidades[i] + ")", pedido || "Libre", rango + (pedido ? " · " + estado : "")]);
    });
    const unidadMargen = i => i === 2 ? "puntos porcentuales" : "MPa";
    const ubicacion = e => "rollo " + e.rollo + ", radio " + numero(e.r) + " m y altura local " + numero(e.z) + " m";
    elemento("faltas").replaceChildren();
    elemento("limitante").textContent = peor.margen < 0 ? "Límites incumplidos" :
        "Menor margen normalizado: límite " + (limite.lado ? "máximo" : "mínimo") + " de " +
        nombres[limite.i].toLowerCase() + ", margen de " + numero(peor.margen) + " " + unidadMargen(limite.i) + " en " + ubicacion(extremo) + ".";
    for (const d of seleccion.detalles.filter(d => d.margen < 0)) {
        const li = document.createElement("li");
        li.textContent = nombres[d.limite.i] + " · " + (d.limite.lado ? "supera el máximo" : "por debajo del mínimo") +
            " por " + numero(-d.margen) + " " + unidadMargen(d.limite.i) + " en " + ubicacion(d.extremo) + ".";
        elemento("faltas").append(li);
    }
    if (cumple && seleccion.anterior) {
        const anterior = seleccion.anterior;
        const p = anterior.peor;
        elemento("limitante").textContent += p.margen >= 0 ? " La alternativa más corta comparada requiere extrapolación." :
            " Al acortar a " + numero(anterior.receta.liberacion_h) +
            " h, la alternativa anterior incumple " + nombres[p.limite.i].toLowerCase() +
            " por " + numero(-p.margen) + " " + unidadMargen(p.limite.i) + " en el rollo " + p.extremo.rollo +
            " (r = " + numero(p.extremo.r) + " m, z = " + numero(p.extremo.z) + " m).";
    }
    const ref = base.propiedades[limite.nombre][limite.lado];
    trazos = [
        {nombre:"Consigna", color:"#a34200", grosor:4, guion:[], h:receta.h, y:receta.orden},
        {nombre:"Gas del escenario", color:"#735800", grosor:2.5, guion:[2, 4], h:receta.h, y:receta.gas},
        {nombre:"Acero limitante", color:"#006c88", grosor:4, guion:[], h:receta.h, y:extremo.acero},
        {nombre:"Consigna", color:"#402210", grosor:2, guion:[12, 7], h:base.h, y:base.orden},
        {nombre:"Acero limitante", color:"#472078", grosor:2, guion:[9, 4, 2, 4], h:base.h, y:ref.acero}
    ];
    elemento("leyenda").replaceChildren();
    for (const [titulo, series] of [["Receta consultada", trazos.slice(0, 3)], ["Referencia", trazos.slice(3)]]) {
        const grupo = document.createElement("section");
        const encabezado = document.createElement("strong");
        encabezado.textContent = titulo;
        grupo.append(encabezado);
        for (const serie of series) {
            const fila = document.createElement("span");
            const muestra = document.createElementNS("http://www.w3.org/2000/svg", "svg");
            muestra.setAttribute("viewBox", "0 0 50 12");
            muestra.setAttribute("aria-hidden", "true");
            const linea = document.createElementNS(muestra.namespaceURI, "path");
            linea.setAttribute("d", "M1 6 H49");
            linea.setAttribute("stroke", serie.color);
            linea.setAttribute("stroke-width", serie.grosor);
            linea.setAttribute("stroke-dasharray", serie.guion.join(" ") || "none");
            muestra.append(linea);
            fila.append(muestra, serie.nombre);
            grupo.append(fila);
        }
        elemento("leyenda").append(grupo);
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
    }
    if (!limites.length) {
        elemento("mensaje").textContent = "Introduzca al menos un límite.";
        return;
    }
    presentar(buscar(limites), limites);
}

mostrarOrigen();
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
    rangosDeAjuste(null);
    elemento("mensaje").textContent = "";
});
window.addEventListener("resize", () => { if (!elemento("resultado").hidden) dibujar(); });

