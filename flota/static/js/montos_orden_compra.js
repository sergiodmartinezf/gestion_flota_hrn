document.addEventListener('DOMContentLoaded', function () {
    const neto = document.getElementById('id_monto_neto');
    const impuesto = document.getElementById('id_impuesto');
    const total = document.getElementById('id_monto_total');
    if (!neto || !impuesto || !total) return;

    const ivaPorcentaje = 19;

    function leerMonto(campo) {
        if (campo.value === '') return null;
        const valor = Number(campo.value);
        return Number.isSafeInteger(valor) && valor >= 0 ? valor : null;
    }

    neto.addEventListener('input', function () {
        const valor = leerMonto(neto);
        if (valor === null) {
            impuesto.value = '';
            total.value = '';
            return;
        }
        const iva = Math.floor((valor * ivaPorcentaje + 50) / 100);
        impuesto.value = iva;
        total.value = valor + iva;
    });

    total.addEventListener('input', function () {
        const valor = leerMonto(total);
        if (valor === null) {
            neto.value = '';
            impuesto.value = '';
            return;
        }
        const valorNeto = Math.floor((valor * 100 + Math.floor((100 + ivaPorcentaje) / 2)) / (100 + ivaPorcentaje));
        neto.value = valorNeto;
        impuesto.value = valor - valorNeto;
    });
});
