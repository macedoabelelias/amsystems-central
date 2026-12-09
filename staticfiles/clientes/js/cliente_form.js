
document.addEventListener("DOMContentLoaded", function () {
    const tipoPessoa = document.getElementById("id_tipo_pessoa");
    const documento = document.getElementById("id_cpf_cnpj");

    const telefone = document.getElementById("id_telefone");
    const celular = document.getElementById("id_celular");

    const cep = document.getElementById("id_cep");
    const logradouro = document.getElementById("id_logradouro");
    const bairro = document.getElementById("id_bairro");
    const cidade = document.getElementById("id_cidade");
    const estado = document.getElementById("id_estado");

    // ============================================================
    // FUNÇÕES AUXILIARES
    // ============================================================

    function somenteNumeros(valor) {
        return (valor || "").replace(/\D/g, "");
    }

    function somenteAlfanumericos(valor) {
        return (valor || "")
            .toUpperCase()
            .replace(/[^0-9A-Z]/g, "");
    }

    // ============================================================
    // CPF
    // ============================================================

    function validarCPF(cpf) {
        cpf = somenteNumeros(cpf);

        if (cpf.length !== 11 || /^(\d)\1{10}$/.test(cpf)) {
            return false;
        }

        let soma = 0;

        for (let i = 0; i < 9; i++) {
            soma += Number(cpf[i]) * (10 - i);
        }

        let resto = soma % 11;
        let dv1 = resto < 2 ? 0 : 11 - resto;

        if (Number(cpf[9]) !== dv1) {
            return false;
        }

        soma = 0;

        for (let i = 0; i < 10; i++) {
            soma += Number(cpf[i]) * (11 - i);
        }

        resto = soma % 11;
        let dv2 = resto < 2 ? 0 : 11 - resto;

        return Number(cpf[10]) === dv2;
    }

    function formatarCPF(valor) {
        valor = somenteNumeros(valor).slice(0, 11);

        if (valor.length > 9) {
            return valor.slice(0, 3) + "." +
                valor.slice(3, 6) + "." +
                valor.slice(6, 9) + "-" +
                valor.slice(9, 11);
        }

        if (valor.length > 6) {
            return valor.slice(0, 3) + "." +
                valor.slice(3, 6) + "." +
                valor.slice(6);
        }

        if (valor.length > 3) {
            return valor.slice(0, 3) + "." + valor.slice(3);
        }

        return valor;
    }

    // ============================================================
    // CNPJ ALFANUMÉRICO
    // ============================================================

    function calcularDV_CNPJ(base) {
        const pesos = base.length === 12
            ? [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
            : [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

        let soma = 0;

        for (let i = 0; i < base.length; i++) {
            soma += (base.charCodeAt(i) - 48) * pesos[i];
        }

        const resto = soma % 11;

        return resto < 2 ? "0" : String(11 - resto);
    }

    function validarCNPJ(cnpj) {
        cnpj = somenteAlfanumericos(cnpj);

        if (!/^[0-9A-Z]{12}[0-9]{2}$/.test(cnpj)) {
            return false;
        }

        if (/^([0-9A-Z])\1{11}/.test(cnpj)) {
            return false;
        }

        const dv1 = calcularDV_CNPJ(cnpj.slice(0, 12));

        if (cnpj[12] !== dv1) {
            return false;
        }

        const dv2 = calcularDV_CNPJ(cnpj.slice(0, 13));

        return cnpj[13] === dv2;
    }

    function formatarCNPJ(valor) {
        valor = somenteAlfanumericos(valor).slice(0, 14);

        if (valor.length > 12) {
            return valor.slice(0, 2) + "." +
                valor.slice(2, 5) + "." +
                valor.slice(5, 8) + "/" +
                valor.slice(8, 12) + "-" +
                valor.slice(12, 14);
        }

        if (valor.length > 8) {
            return valor.slice(0, 2) + "." +
                valor.slice(2, 5) + "." +
                valor.slice(5, 8) + "/" +
                valor.slice(8);
        }

        if (valor.length > 5) {
            return valor.slice(0, 2) + "." +
                valor.slice(2, 5) + "." +
                valor.slice(5);
        }

        if (valor.length > 2) {
            return valor.slice(0, 2) + "." + valor.slice(2);
        }

        return valor;
    }

    // ============================================================
    // MÁSCARA E VALIDAÇÃO DO DOCUMENTO
    // ============================================================

    if (tipoPessoa && documento) {
        function aplicarMascaraDocumento() {
            if (tipoPessoa.value === "PF") {
                documento.value = formatarCPF(documento.value);
            } else {
                documento.value = formatarCNPJ(documento.value);
            }

            documento.setCustomValidity("");
        }

        function validarDocumento() {
            const valor = tipoPessoa.value === "PF"
                ? somenteNumeros(documento.value)
                : somenteAlfanumericos(documento.value);

            if (!valor) {
                documento.setCustomValidity("Informe o CPF ou CNPJ.");
                return false;
            }

            if (tipoPessoa.value === "PF") {
                if (!validarCPF(valor)) {
                    documento.setCustomValidity("CPF inválido. Verifique os números informados.");
                    return false;
                }
            } else {
                if (!validarCNPJ(valor)) {
                    documento.setCustomValidity("CNPJ inválido. Verifique os números informados.");
                    return false;
                }
            }

            documento.setCustomValidity("");
            return true;
        }

        documento.addEventListener("input", aplicarMascaraDocumento);
        documento.addEventListener("blur", validarDocumento);

        tipoPessoa.addEventListener("change", function () {
            documento.value = "";
            documento.setCustomValidity("");
        });

        aplicarMascaraDocumento();
    }

    // ============================================================
    // TELEFONE E CELULAR
    // ============================================================

    function formatarTelefone(valor) {
        valor = somenteNumeros(valor).slice(0, 11);

        if (valor.length <= 2) {
            return valor;
        }

        if (valor.length <= 6) {
            return "(" + valor.slice(0, 2) + ") " + valor.slice(2);
        }

        if (valor.length <= 10) {
            return "(" + valor.slice(0, 2) + ") " +
                valor.slice(2, 6) + "-" + valor.slice(6);
        }

        return "(" + valor.slice(0, 2) + ") " +
            valor.slice(2, 7) + "-" + valor.slice(7);
    }

    function aplicarMascaraTelefone(campo) {
        if (!campo) return;
        campo.value = formatarTelefone(campo.value);
    }

    [telefone, celular].forEach(function (campo) {
        if (!campo) return;

        campo.addEventListener("input", function () {
            aplicarMascaraTelefone(campo);
        });

        aplicarMascaraTelefone(campo);
    });

    // ============================================================
    // CEP
    // ============================================================

    let consultaCEPAtual = 0;
    let controladorCEP = null;

    function formatarCEP(valor) {
        valor = somenteNumeros(valor).slice(0, 8);

        if (valor.length > 5) {
            return valor.slice(0, 5) + "-" + valor.slice(5);
        }

        return valor;
    }

    function limparEndereco() {
        [logradouro, bairro, cidade, estado].forEach(function (campo) {
            if (campo) campo.value = "";
        });
    }

    async function consultarCEP() {
        const valor = somenteNumeros(cep.value);
        const consulta = ++consultaCEPAtual;

        if (controladorCEP) {
            controladorCEP.abort();
            controladorCEP = null;
        }

        if (!valor) {
            limparEndereco();
            return;
        }

        if (valor.length !== 8) {
            limparEndereco();
            return;
        }

        cep.value = formatarCEP(valor);

        controladorCEP = new AbortController();

        const camposEndereco = [logradouro, bairro, cidade, estado];

        camposEndereco.forEach(function (campo) {
            if (campo) campo.value = "Consultando...";
        });

        try {
            const resposta = await fetch(
                "https://viacep.com.br/ws/" + valor + "/json/",
                {
                    signal: controladorCEP.signal
                }
            );

            if (!resposta.ok) {
                throw new Error("Falha na consulta.");
            }

            const dados = await resposta.json();

            // Ignora respostas de consultas anteriores.
            if (consulta !== consultaCEPAtual) return;

            if (dados.erro) {
                limparEndereco();
                alert("CEP não encontrado.");
                return;
            }

            if (logradouro) logradouro.value = dados.logradouro || "";
            if (bairro) bairro.value = dados.bairro || "";
            if (cidade) cidade.value = dados.localidade || "";
            if (estado) estado.value = dados.uf || "";

        } catch (erro) {
            if (erro.name === "AbortError") return;

            if (consulta === consultaCEPAtual) {
                limparEndereco();
                alert("Não foi possível consultar o CEP. Verifique sua conexão.");
            }
        } finally {
            if (consulta === consultaCEPAtual) {
                controladorCEP = null;
            }
        }
    }

    if (cep) {
        cep.addEventListener("input", function () {
            cep.value = formatarCEP(cep.value);
        });

        cep.addEventListener("blur", consultarCEP);

        cep.value = formatarCEP(cep.value);
    }

    // ============================================================
    // VALIDAÇÃO ANTES DO ENVIO
    // ============================================================

    if (documento && documento.form) {
        documento.form.addEventListener("submit", function (evento) {
            if (!validarDocumento()) {
                evento.preventDefault();
                documento.reportValidity();
                documento.focus();
            }
        });
    }
});
