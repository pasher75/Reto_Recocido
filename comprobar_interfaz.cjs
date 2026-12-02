const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright");

async function verificar() {
    const python = process.argv[2] || "python";
    const resultado = execFileSync(python, ["comprobar_recetas.py"], {cwd: __dirname, encoding: "utf8"});
    const referencia = JSON.parse(resultado);
    const opciones = {headless: true};
    if (process.argv[3]) opciones.executablePath = process.argv[3];
    const navegador = await chromium.launch(opciones);
    try {
        const pagina = await navegador.newPage();
        const fallos = [];
        pagina.on("pageerror", e => fallos.push(e.message));
        await pagina.context().setOffline(true);
        await pagina.goto(pathToFileURL(path.join(__dirname, "interfaz", "index.html")).href);
        async function consultar(valores) {
            for (const campo of await pagina.locator("input").all()) await campo.fill("");
            for (const [id, valor] of Object.entries(valores)) await pagina.locator("#" + id).fill(String(valor));
            await pagina.getByRole("button", {name: "Buscar receta"}).click();
        }
        assert.ok(await pagina.locator("input").evaluateAll(inputs => inputs.every(input => input.value === "")));
        await pagina.locator("#origen summary").click();
        const formatear = n => n.toLocaleString("es-MX", {maximumFractionDigits: 2});
        assert.ok((await pagina.locator("#rangos").innerText()).includes(referencia.dominio[1].map(formatear).join(" – ")));
        assert.equal(await pagina.locator("#publicadas tr").count(), 7);
        assert.match(await pagina.locator("#fuentePublicada").innerText(), /Alzreedy/);
        for (const [nombre, limites] of Object.entries(referencia.entradas)) {
            await consultar(limites);
            const [id, cumple] = referencia.busquedas[nombre];
            assert.equal(await pagina.locator("#resultado").getAttribute("data-receta"), id);
            const estado = referencia.fuera_de_rango[nombre] ? /Objetivo fuera del alcance/ :
                cumple ? /menor duración/ : /Ninguna receta/;
            assert.match(await pagina.locator("#mensaje").innerText(), estado);
            assert.equal(await pagina.locator("#predicciones tr").count(), 3);
            assert.equal(await pagina.locator("#fases tr").count(), 3);
            assert.equal((await pagina.locator("#duracion").innerText()).includes("Ahorro"), cumple);
            if (nombre === "extrapolacion" || (nombre === "captura" && !referencia.captura.en_dominio)) {
                assert.match(await pagina.locator("#fuentePropiedades").innerText(), /Extrapolación/);
                assert.match(await pagina.locator("#mensaje").innerText(), /Comparación más cercana/);
            }
            if (nombre === "captura") {
                const misses = referencia.captura.limites.filter(d => d.margen < 0);
                const filas = await pagina.locator("#faltas li").allInnerTexts();
                assert.equal(filas.length, misses.length);
                for (const [i, d] of misses.entries()) {
                    assert.ok(filas[i].includes(formatear(-d.margen) + " MPa en rollo " + d.rollo));
                    assert.ok(filas[i].includes("radio " + formatear(d.r) + " m y altura local " + formatear(d.z) + " m"));
                }
                const elongacion = referencia.captura.limites.filter(d => d.propiedad === "elongacion");
                assert.ok((await pagina.locator("#predicciones tr").nth(2).innerText()).includes(elongacion.map(d => formatear(d.valor)).join(" – ")));
            }
            if (nombre === "extrapolacion") assert.equal(await pagina.locator("#faltas li").count(), 0);
            if (nombre === "fuera") assert.match(await pagina.locator("#cobertura").innerText(), /intervalo solicitado de alargamiento/);
            const coherente = await pagina.evaluate(id => {
                const r = biblioteca.recetas.find(v => v.id === id);
                return trazos[0].y === r.orden && trazos[1].y === r.gas &&
                    Object.values(r.propiedades).flat().some(v => v.acero === trazos[2].y) &&
                    trazos[3].y === base.orden && base.id === biblioteca.base;
            }, id);
            assert.ok(coherente);
        }
        for (const [valores, mensaje] of [[{}, /al menos/],
                                           [{cedencia0: 350, cedencia1: 340}, /mínimo supera/]]) {
            await consultar(valores);
            assert.match(await pagina.locator("#mensaje").innerText(), mensaje);
            assert.ok(await pagina.locator("#resultado").isHidden());
        }
        await pagina.setViewportSize({width: 375, height: 720});
        await consultar({elongacion0: 28});
        assert.ok(await pagina.locator("#resultado").isVisible());
        assert.ok(await pagina.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        assert.deepEqual(fallos, []);
        console.log("Búsquedas, perfiles, límites y vista móvil verificados en un navegador sin conexión.");
    } finally {
        await navegador.close();
    }
}

verificar().catch(error => {
    console.error(error);
    process.exitCode = 1;
});

