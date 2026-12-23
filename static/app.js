const $ = (id) => document.getElementById(id);
const known = (value) => !["", "Bilinmiyor", "Okunamıyor"].includes(value);
const money = (value, currency) =>
  known(value)
    ? `${Number(value).toLocaleString("tr", { minimumFractionDigits: 2 })} ${known(currency) ? currency : ""}`
    : "Bilinmiyor";
const day = (value) => {
  const date = new Date(`${value}T00:00`);
  return Number.isNaN(date.valueOf())
    ? value
    : date.toLocaleDateString("tr", { day: "numeric", month: "long", year: "numeric" });
};

function element(tag, text, className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

function showFile() {
  const file = $("file").files[0];
  if (!file) return;
  URL.revokeObjectURL($("preview").src);
  $("preview").hidden = false;
  $("preview").src = URL.createObjectURL(file);
  $("name").textContent = file.name;
  $("outcome").classList.remove("filled");
  for (const id of ["message", "again", "result"]) $(id).hidden = true;
}

function say(text, kind = "") {
  $("message").textContent = text ?? "";
  $("message").className = `message ${kind}`;
  $("message").hidden = !text;
}

function showResult(receipt, check) {
  $("company").textContent = receipt.CompanyName;
  $("total").textContent = money(receipt.TotalAmountWithVAT, receipt.Currency);
  $("total").classList.toggle("check", check.includes("TotalAmountWithVAT"));
  const type = [receipt.ExpenseType, receipt.ClosestExpenseTypeName];
  const rows = [
    ["Tarih", day(receipt.ReceiptDate), "ReceiptDate"],
    ["KDV oranı", known(receipt.AverageVATPercentage) ? `%${receipt.AverageVATPercentage}` : "Bilinmiyor", "AverageVATPercentage"],
    ["Matrah", money(receipt.TaxBase, receipt.Currency), "TaxBase"],
    ["Masraf türü", [...new Set(type.filter(known))].join(", ") || "Bilinmiyor"],
    ["Okuma güveni", known(receipt.OCRAccuracy) ? `%${receipt.OCRAccuracy}` : "Bilinmiyor"],
  ];
  $("fields").replaceChildren(...rows.map(([label, value, field]) => {
    const row = document.createElement("div");
    row.append(element("dt", label), element("dd", value, check.includes(field) ? "check" : ""));
    return row;
  }));
  $("items").hidden = !receipt.Items.length;
  $("items").tBodies[0].replaceChildren(...receipt.Items.map((item) => {
    const row = document.createElement("tr");
    row.append(
      element("td", item.ProductName),
      element("td", known(item.VATPercentage) ? `%${item.VATPercentage}` : "–"),
      element("td", money(item.AmountWithVAT_TL, "TRY")),
    );
    return row;
  }));
  $("json").textContent = JSON.stringify(receipt, null, 2);
  $("result").hidden = false;
}

async function send(skipDuplicate) {
  const body = new FormData($("form"));
  body.append("file", $("file").files[0]);
  body.append("skip_duplicate", skipDuplicate);
  $("outcome").classList.add("filled");
  $("result").hidden = $("again").hidden = true;
  $("send").disabled = $("file").disabled = true;
  say("Fiş okunuyor…");
  try {
    const response = await fetch("/upload", { method: "POST", body });
    const answer = await response.json();
    if (!response.ok) throw new Error(typeof answer.detail === "string" ? answer.detail : "");
    const valid = answer.result?.expenseIsValid;
    if (answer.status !== "done") say(answer.message, "problem");
    else if (!valid) say("Bu görsel geçerli bir fiş veya fatura değil.", "problem");
    else say(answer.warning && `${answer.warning} Değerleri kontrol edin.`, "problem");
    if (valid) showResult(answer.result, answer.check);
    $("again").hidden = answer.status !== "duplicate";
  } catch (error) {
    const lost = error instanceof TypeError || error instanceof SyntaxError || !error.message;
    say(lost ? "Sunucudan yanıt alınamadı. Yeniden deneyin." : error.message, "problem");
  } finally {
    $("send").disabled = $("file").disabled = false;
  }
}

$("file").addEventListener("change", showFile);
$("preview").addEventListener("error", () => { $("preview").hidden = true; }); // PDF, HEIC
$("form").addEventListener("submit", (event) => { event.preventDefault(); send(false); });
$("again").addEventListener("click", () => send(true));
$("copy").addEventListener("click", async () => {
  await navigator.clipboard.writeText($("json").textContent);
  $("copy").textContent = "Kopyalandı";
  setTimeout(() => { $("copy").textContent = "Kopyala"; }, 2000);
});
for (const type of ["dragover", "dragleave", "drop"]) {
  $("drop").addEventListener(type, (event) => {
    event.preventDefault();
    $("drop").classList.toggle("over", type === "dragover");
    if (type === "drop" && event.dataTransfer.files.length && !$("file").disabled) {
      $("file").files = event.dataTransfer.files;
      showFile();
    }
  });
}
