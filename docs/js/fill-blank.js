window.createFillBlank = function (containerId, options) {
  const container = document.getElementById(containerId);
  if (!container) return;

  // options は文字列（正解1つ）または { answer, answers, placeholder, caseSensitive } を受け取る
  const config =
    typeof options === "string"
      ? { answers: [options], placeholder: "...", caseSensitive: false }
      : {
          answers: options.answers || (options.answer ? [options.answer] : []),
          placeholder: options.placeholder || "...",
          caseSensitive: Boolean(options.caseSensitive),
        };

  const normalize = (str) => {
    const trimmed = str.trim().replace(/\s+/g, " ");
    return config.caseSensitive ? trimmed : trimmed.toLowerCase();
  };

  const accepted = config.answers.map(normalize);

  // UI要素の生成
  container.classList.add("q-fill-blank-box");

  const input = document.createElement("input");
  input.type = "text";
  input.placeholder = config.placeholder;
  input.className = "q-fill-blank-input";
  input.setAttribute("aria-label", "穴埋め解答欄");

  const checkBtn = document.createElement("button");
  checkBtn.type = "button";
  checkBtn.textContent = "確認";
  checkBtn.className = "q-fill-blank-btn q-fill-blank-btn-secondary";

  const revealBtn = document.createElement("button");
  revealBtn.type = "button";
  revealBtn.textContent = "正解";
  revealBtn.className = "q-fill-blank-btn q-fill-blank-btn-secondary";

  const feedback = document.createElement("span");
  feedback.className = "q-fill-blank-feedback";

  // 採点処理
  const judge = () => {
    const userVal = normalize(input.value);
    if (!userVal) {
      feedback.textContent = "入力してください。";
      feedback.className = "q-fill-blank-feedback is-warn";
      return;
    }
    const isCorrect = accepted.includes(userVal);
    const displayAnswers = config.answers.join(" / ");
    if (isCorrect) {
      feedback.textContent = `✓ 正解: ${displayAnswers}`;
      feedback.className = "q-fill-blank-feedback is-ok";
    } else {
      feedback.textContent = `✕ おしい: ${displayAnswers}`;
      feedback.className = "q-fill-blank-feedback is-ng";
    }
  };

  checkBtn.addEventListener("click", judge);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      judge();
    }
  });
  
  revealBtn.addEventListener("click", () => {
    const displayAnswers = config.answers.join(" / ");
    feedback.textContent = `正解: ${displayAnswers}`;
    feedback.className = "q-fill-blank-feedback is-reveal";
  });

  //container.append(input, checkBtn, revealBtn, feedback);
  container.append(input, checkBtn, feedback);
};