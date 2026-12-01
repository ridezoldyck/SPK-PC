import numpy as np

def hitung_topsis(nilai_matrix, bobot, tipe_kriteria):
    matrix = np.array(nilai_matrix, dtype=float)
    bobot  = np.array(bobot, dtype=float)

    if bobot.sum() == 0:
        return [0.0] * len(nilai_matrix)

    bobot_norm = bobot / bobot.sum()

    # Normalisasi matriks
    norm = np.sqrt((matrix ** 2).sum(axis=0))
    norm[norm == 0] = 1
    r = matrix / norm

    # Matriks terbobot
    v = r * bobot_norm

    # Solusi ideal positif & negatif
    a_plus  = []
    a_minus = []
    for j, tipe in enumerate(tipe_kriteria):
        if tipe == 'benefit':
            a_plus.append(v[:, j].max())   # benefit → max = terbaik
            a_minus.append(v[:, j].min())
        else:  # cost
            a_plus.append(v[:, j].min())   # cost → min = terbaik
            a_minus.append(v[:, j].max())

    a_plus  = np.array(a_plus)
    a_minus = np.array(a_minus)

    d_plus  = np.sqrt(((v - a_plus)  ** 2).sum(axis=1))
    d_minus = np.sqrt(((v - a_minus) ** 2).sum(axis=1))

    denom = d_plus + d_minus
    denom[denom == 0] = 1
    cc = d_minus / denom

    # DEBUG
    print("=== DEBUG TOPSIS ===")
    print(f"Bobot norm: {bobot_norm}")
    print(f"Tipe: {tipe_kriteria}")
    print(f"A+: {a_plus}")
    print(f"A-: {a_minus}")
    for i, (dp, dm, c) in enumerate(zip(d_plus, d_minus, cc)):
        print(f"  Alt{i+1}: d+={dp:.4f} d-={dm:.4f} cc={c:.4f}")

    return cc.tolist()