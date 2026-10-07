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
    // CPF / CNPJ
    // ============================================================

    if (tipoPessoa && documento) {

        function somenteNumeros(valor) {
            return valor.replace(/\D/g, "");
        }


        function somenteAlfanumericos(valor) {
            return valor
                .toUpperCase()
                .replace(/[^0-9A-Z]/g, "");
        }


        function formatarCPF(valor) {

            valor = somenteNumeros(valor).slice(0, 11);

            if (valor.length > 9) {
                return (
                    valor.slice(0, 3) +
                    "." +
                    valor.slice(3, 6) +
                    "." +
                    valor.slice(6, 9) +
                    "-" +
                    valor.slice(9, 11)
                );
            }

            if (valor.length > 6) {
                return (
                    valor.slice(0, 3) +
                    "." +
                    valor.slice(3, 6) +
                    "." +
                    valor.slice(6)
                );
            }

            if (valor.length > 3) {
                return (
                    valor.slice(0, 3) +
                    "." +
                    valor.slice(3)
                );
            }

            return valor;
        }


        function formatarCNPJ(valor) {

            valor = somenteAlfanumericos(valor).slice(0, 14);

            if (valor.length > 12) {
                return (
                    valor.slice(0, 2) +
                    "." +
                    valor.slice(2, 5) +
                    "." +
                    valor.slice(5, 8) +
                    "/" +
                    valor.slice(8, 12) +
                    "-" +
                    valor.slice(12, 14)
                );
            }

            if (valor.length > 8) {
                return (
                    valor.slice(0, 2) +
                    "." +
                    valor.slice(2, 5) +
                    "." +
                    valor.slice(5, 8) +
                    "/" +
                    valor.slice(8)
                );
            }

            if (valor.length > 5) {
                return (
                    valor.slice(0, 2) +
                    "." +
                    valor.slice(2, 5) +
                    "." +
                    valor.slice(5)
                );
            }

            if (valor.length > 2) {
                return (
                    valor.slice(0, 2) +
                    "." +
                    valor.slice(2)
                );
            }

            return valor;
        }


        function aplicarMascaraDocumento() {

            if (tipoPessoa.value === "PF") {

                documento.value = formatarCPF(
                    documento.value
                );

            } else {

                documento.value = formatarCNPJ(
                    documento.value
                );

            }
        }


        documento.addEventListener(
            "input",
            aplicarMascaraDocumento
        );


        tipoPessoa.addEventListener(
            "change",
            function () {

                documento.value = "";

                aplicarMascaraDocumento();

            }
        );


        // Aplica também quando o formulário de edição abre
        aplicarMascaraDocumento();
    }


    // ============================================================
    // TELEFONE / CELULAR
    // ============================================================

    function somenteNumerosTelefone(valor) {

        return valor
            .replace(/\D/g, "")
            .slice(0, 11);

    }


    function formatarTelefone(valor) {

        valor = somenteNumerosTelefone(valor);


        // Até 2 dígitos
        if (valor.length <= 2) {
            return valor;
        }


        // Até 6 dígitos
        if (valor.length <= 6) {

            return (
                "(" +
                valor.slice(0, 2) +
                ") " +
                valor.slice(2)
            );

        }


        // Telefone fixo - 10 dígitos
        if (valor.length <= 10) {

            return (
                "(" +
                valor.slice(0, 2) +
                ") " +
                valor.slice(2, 6) +
                "-" +
                valor.slice(6, 10)
            );

        }


        // Celular - 11 dígitos
        return (
            "(" +
            valor.slice(0, 2) +
            ") " +
            valor.slice(2, 7) +
            "-" +
            valor.slice(7, 11)
        );
    }


    function aplicarMascaraTelefone(campo) {

        if (!campo) {
            return;
        }

        campo.value = formatarTelefone(
            campo.value
        );

    }


    if (telefone) {

        telefone.addEventListener(
            "input",
            function () {

                aplicarMascaraTelefone(
                    telefone
                );

            }
        );

        // Aplica a máscara nos dados já existentes
        // quando o formulário de edição é aberto
        aplicarMascaraTelefone(telefone);
    }


    if (celular) {

        celular.addEventListener(
            "input",
            function () {

                aplicarMascaraTelefone(
                    celular
                );

            }
        );

        // Aplica a máscara nos dados já existentes
        // quando o formulário de edição é aberto
        aplicarMascaraTelefone(celular);
    }


    // ============================================================
    // CEP
    // ============================================================

    if (cep) {

        function formatarCEP(valor) {

            valor = valor
                .replace(/\D/g, "")
                .slice(0, 8);

            if (valor.length > 5) {

                return (
                    valor.slice(0, 5) +
                    "-" +
                    valor.slice(5, 8)
                );

            }

            return valor;
        }


        function limparEndereco() {

            if (logradouro) {
                logradouro.value = "";
            }

            if (bairro) {
                bairro.value = "";
            }

            if (cidade) {
                cidade.value = "";
            }

            if (estado) {
                estado.value = "";
            }

        }


        async function consultarCEP() {

            const valor = cep.value
                .replace(/\D/g, "");


            if (!valor) {

                limparEndereco();

                return;
            }


            if (valor.length !== 8) {

                limparEndereco();

                return;
            }


            cep.value = formatarCEP(valor);


            if (logradouro) {
                logradouro.value = "Consultando...";
            }

            if (bairro) {
                bairro.value = "Consultando...";
            }

            if (cidade) {
                cidade.value = "Consultando...";
            }

            if (estado) {
                estado.value = "Consultando...";
            }


            try {

                const resposta = await fetch(
                    "https://viacep.com.br/ws/" +
                    valor +
                    "/json/"
                );


                if (!resposta.ok) {

                    throw new Error(
                        "Erro na consulta do CEP."
                    );

                }


                const dados =
                    await resposta.json();


                if (dados.erro) {

                    limparEndereco();

                    alert(
                        "CEP não encontrado."
                    );

                    return;
                }


                if (logradouro) {
                    logradouro.value =
                        dados.logradouro || "";
                }

                if (bairro) {
                    bairro.value =
                        dados.bairro || "";
                }

                if (cidade) {
                    cidade.value =
                        dados.localidade || "";
                }

                if (estado) {
                    estado.value =
                        dados.uf || "";
                }


            } catch (erro) {

                limparEndereco();

                alert(
                    "Não foi possível consultar o CEP. " +
                    "Verifique sua conexão com a internet."
                );

            }

        }


        cep.addEventListener(
            "input",
            function () {

                cep.value =
                    formatarCEP(cep.value);

            }
        );


        cep.addEventListener(
            "blur",
            consultarCEP
        );


        // Aplica máscara no CEP já existente
        cep.value =
            formatarCEP(cep.value);

    }

});