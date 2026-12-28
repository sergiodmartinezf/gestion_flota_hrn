IVA_PORCENTAJE = 19


def impuesto_desde_neto(neto):
    return (neto * IVA_PORCENTAJE + 50) // 100


def neto_desde_total(total):
    return (total * 100 + (100 + IVA_PORCENTAJE) // 2) // (100 + IVA_PORCENTAJE)
