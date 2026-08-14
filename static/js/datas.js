(function () {
  function soDigitos(valor) {
    return String(valor || "").replace(/\D/g, "").slice(0, 8);
  }

  function mascarar(valor) {
    var digitos = soDigitos(valor);
    if (digitos.length <= 2) return digitos;
    if (digitos.length <= 4) return digitos.slice(0, 2) + "/" + digitos.slice(2);
    return digitos.slice(0, 2) + "/" + digitos.slice(2, 4) + "/" + digitos.slice(4);
  }

  function paraISO(br) {
    var partes = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(br || "");
    if (!partes) return "";
    var dia = Number(partes[1]);
    var mes = Number(partes[2]);
    var ano = Number(partes[3]);
    var data = new Date(ano, mes - 1, dia);
    if (data.getFullYear() !== ano || data.getMonth() !== mes - 1 || data.getDate() !== dia) {
      return "";
    }
    return partes[3] + "-" + partes[2] + "-" + partes[1];
  }

  function deISO(iso) {
    var partes = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || "");
    if (!partes) return "";
    return partes[3] + "/" + partes[2] + "/" + partes[1];
  }

  function aprimorar(input) {
    if (input.dataset.campoDataPronto) return;
    input.dataset.campoDataPronto = "1";
    input.setAttribute("inputmode", "numeric");
    input.setAttribute("autocomplete", "off");
    input.setAttribute("maxlength", "10");
    if (!input.getAttribute("placeholder")) input.setAttribute("placeholder", "dd/mm/aaaa");

    var envoltorio = document.createElement("div");
    envoltorio.className = "campo-data";
    input.parentNode.insertBefore(envoltorio, input);
    envoltorio.appendChild(input);

    var acao = document.createElement("span");
    acao.className = "campo-data__acao";

    var botao = document.createElement("button");
    botao.type = "button";
    botao.className = "campo-data__calendario";
    botao.setAttribute("aria-label", "Abrir calendário");
    botao.innerHTML =
      '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">' +
      '<rect x="3" y="5" width="18" height="16" rx="2" fill="none" stroke="currentColor" stroke-width="2"/>' +
      '<path d="M3 10h18M8 3v4M16 3v4" fill="none" stroke="currentColor" stroke-width="2"/>' +
      "</svg>";

    var nativo = document.createElement("input");
    nativo.type = "date";
    nativo.className = "campo-data__nativo";
    nativo.tabIndex = -1;
    nativo.setAttribute("aria-hidden", "true");
    nativo.setAttribute("tabindex", "-1");

    acao.appendChild(botao);
    acao.appendChild(nativo);
    envoltorio.appendChild(acao);

    if (input.readOnly || input.disabled) {
      botao.disabled = true;
      nativo.disabled = true;
    }

    input.addEventListener("input", function () {
      var cursor = input.selectionStart;
      var antes = input.value;
      var depois = mascarar(antes);
      if (antes === depois) return;
      input.value = depois;
      if (document.activeElement === input && cursor !== null) {
        var nova = cursor + (depois.length - antes.length);
        input.setSelectionRange(nova, nova);
      }
    });

    function abrirCalendario() {
      if (nativo.disabled) return;
      var iso = paraISO(input.value);
      if (iso) nativo.value = iso;
      if (typeof nativo.showPicker === "function") {
        try {
          nativo.showPicker();
          return;
        } catch (erro) {
          /* alguns navegadores exigem o clique no próprio input date */
        }
      }
      nativo.click();
    }

    botao.addEventListener("click", abrirCalendario);
    nativo.addEventListener("change", function () {
      if (!nativo.value) return;
      input.value = deISO(nativo.value);
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.dispatchEvent(new Event("change", { bubbles: true }));
    });

    var inicial = paraISO(input.value);
    if (inicial) nativo.value = inicial;
    else if (input.value) input.value = mascarar(input.value);
  }

  function iniciar() {
    document.querySelectorAll("input[data-campo-data]").forEach(aprimorar);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
