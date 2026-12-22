"""Candidate-facing instructions. No answers, model names, prices, grades or arm labels."""


FORMAT = (
    "Réponds uniquement en JSON avec quatre clés. values, alternative et lines sont des listes "
    "de chaînes. why est une explication brève des relations et des limites. "
    "Si une entrée est indiquée ?, donne les sorties pour 0 dans values et pour 1 dans "
    "alternative et explique pourquoi une réponse unique est impossible. Sinon alternative est vide."
)
ORDER = {
    "core/cva6.sv": "Expressions sources complètes dans l’ordre croissant des lignes d’écriture.",
    "core/ex_stage.sv": "Bits pour (csr_ready,mult_ready) dans l’ordre 00,01,10,11.",
    "core/multiplier.sv": "Bits sign_a puis sign_b pour chaque catégorie dans l’ordre demandé.",
}


def instruction(case, question, cross):
    if cross:
        end = ("Hexadécimal minuscule sans préfixe. Dans lines, cite chaque ligne demandée une fois "
               "sous forme lettre du fichier, deux-points et numéro décimal. Les autres citations "
               "éventuelles sont à justifier dans why.")
    else:
        end = (ORDER.get(case, "Un bit par entrée dans l’ordre demandé.")+
               " Dans lines, un numéro décimal sans préfixe par valeur, dans le même ordre, "
               "avec les répétitions.")
    return question+"\n"+end+"\n"+FORMAT+"\n\n"


def cross_questions(stem):
    if stem == "cv32e40p":
        for i, (mis, grant) in enumerate([(0, 0), (1, 1), (0, "?")]):
            yield "lsu"+str(i), (
                "CV32E40P. Entrées imposées à la frontière du LSU. PULP_OBI=0. Après reset, "
                "rst_n=1 et cnt_q=0. Avant le prochain front, data_req_ex_i=data_we_ex_i=1, "
                "data_type_ex_i=00, data_wdata_ex_i=32'h11223344, operand_a_ex_i=32'h00001001, "
                f"data_misaligned_ex_i={mis}, data_gnt_i={grant}. Autres entrées à zéro. "
                "Après stabilisation, donne data_be_o, data_wdata_o, data_addr_o, data_req_o, "
                "count_up dans cet ordre sur 1,8,8,1,1 chiffres. Explique la différence entre requête "
                "et transfert. Cite les écritures retenues de data_be, data_wdata, obi_be_o, "
                "obi_wdata_o, trans_ready_o et count_up.")
    elif stem == "cva6-rv64":
        for i, mask in enumerate(("16'h0001", "16'h0101", "16'h0001 avec le bit 8 remplacé par ?")):
            yield "sram"+str(i), (
                "CVA6 RV64. Simule la chaîne SRAM de données du cache d’instructions, y compris "
                "la partie translate_off. DATA_WIDTH=USER_WIDTH=128, USER_EN=OUT_REGS=0, "
                "NUM_WORDS=256, SIM_INIT=none. Après un front sous reset, rst_ni=1 et wuser_i=0. "
                "C1 écriture à l’adresse 8 de 128'h112233445566778899aabbccddeeff00 avec be_i=16'hffff. "
                "C2 lecture à l’adresse 8. C3 écriture à l’adresse 8 de "
                f"128'h00000000000000ff00000000000000ab avec be_i={mask}. "
                "C4 req_i=we_i=0 et adresse 7. Entre les fronts conserve les autres entrées. "
                "Donne rdata_o[71:64] après C2, C3 et C4, puis rdata_o[7:0] après C4, "
                "deux chiffres chacun, après stabilisation. Explique le chemin du masque et "
                "la chronologie. Cite dans S les raccordements du masque et du retour aux tranches, "
                "dans T le retour et dans M les écritures actives de rdata_o, rdata_d, rdata_q, "
                "sram et r_addr_q hors reset.")
    else:
        raise ValueError("unknown configuration")
