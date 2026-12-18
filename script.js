
let editor = null;
let remainingSeconds = 30 * 60;
let timerInterval = null;

const starterCode = {
    python: 'print("Hello World")',
    c: '#include <stdio.h>\n\nint main() {\n    printf("Hello World\\n");\n    return 0;\n}',
    cpp: '#include <iostream>\nusing namespace std;\n\nint main() {\n    cout << "Hello World" << endl;\n    return 0;\n}',
    java: 'public class Main {\n    public static void main(String[] args) {\n        System.out.println("Hello World");\n    }\n}'
};

const timerEl = () => document.getElementById('timer');
const resultEl = () => document.getElementById('execution-result');
const languageSelect = () => document.getElementById('language');
const editorHost = () => document.getElementById('monaco-editor');

function setResult(message) {
    const node = resultEl();
    if (node) node.textContent = message;
}

function updateTimer() {
    const timerNode = timerEl();
    if (!timerNode) {
        clearInterval(timerInterval);
        timerInterval = null;
        return;
    }

    const minutes = Math.floor(remainingSeconds / 60);
    const seconds = remainingSeconds % 60;

    timerNode.textContent =
        String(minutes).padStart(2, '0') + ':' +
        String(seconds).padStart(2, '0');

    if (remainingSeconds <= 0) {
        clearInterval(timerInterval);
        timerInterval = null;
        setResult('Time is up!');
        return;
    }

    remainingSeconds--;
}

function startTimer() {
    if (timerInterval !== null || !timerEl()) return;

    updateTimer();
    timerInterval = setInterval(updateTimer, 1000);
}

function stopTimer() {
    clearInterval(timerInterval);
    timerInterval = null;

    const timerNode = timerEl();
    if (timerNode) {
        timerNode.textContent = 'Paused';
    }
    setResult('Timer paused. Resume when ready.');
}

function initializeThemeToggle() {
    const themeToggle = document.getElementById('theme-toggle');
    const themeIcon = document.getElementById('theme-icon');
    const root = document.documentElement;

    if (!themeToggle || !themeIcon) return;

    const updateTheme = theme => {
        root.dataset.theme = theme;
        themeIcon.textContent = theme === 'dark' ? '☀' : '☾';
        themeToggle.setAttribute(
            'aria-label',
            `Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`
        );
    };

    try {
        const savedTheme = localStorage.getItem('codearena-theme');
        if (savedTheme === 'light' || savedTheme === 'dark') {
            updateTheme(savedTheme);
        }
    } catch (error) {
        console.warn('Unable to load the saved theme preference:', error);
    }

    themeToggle.addEventListener('click', function () {
        const nextTheme = root.dataset.theme === 'light' ? 'dark' : 'light';
        updateTheme(nextTheme);

        try {
            localStorage.setItem('codearena-theme', nextTheme);
        } catch (error) {
            console.warn('Unable to save the theme preference:', error);
        }
    });
}

function resetTimer() {
    clearInterval(timerInterval);
    timerInterval = null;
    remainingSeconds = 30 * 60;

    const timerNode = timerEl();
    if (timerNode) timerNode.textContent = '30:00';
    setResult('Timer reset. Ready to solve!');
}

function initializeEditor() {
    const host = editorHost();
    const langSelect = languageSelect();
    const currentLanguage = () =>
        langSelect && langSelect.value ? langSelect.value : 'python';
    const codeForLanguage = language =>
        starterCode[language] || starterCode.python;
    const createFallbackEditor = message => {
        const textarea = document.createElement('textarea');
        textarea.id = 'code-editor';
        textarea.setAttribute('aria-label', 'Write your solution');
        textarea.value = codeForLanguage(currentLanguage());
        host.replaceChildren(textarea);
        editor = {
            getValue: () => textarea.value,
            setValue: value => {
                textarea.value = value;
            }
        };
        setResult(message);
    };

    if (!host) {
        return;
    }

    if (langSelect) {
        langSelect.addEventListener('change', function () {
            const language = this.value;

            if (!editor) return;

            if (typeof monaco !== 'undefined' && editor.getModel) {
                monaco.editor.setModelLanguage(editor.getModel(), language);
            }
            editor.setValue(codeForLanguage(language));
        });
    }

    if (typeof require !== 'function') {
        createFallbackEditor(
            'Monaco could not load. You can still write and run code here.'
        );
        return;
    }

    require.config({
        paths: {
            vs: 'https://cdnjs.cloudflare.com/ajax/libs/monaco-editor/0.52.2/min/vs'
        }
    });

    require.onError = function () {
        if (!editor) {
            createFallbackEditor(
                'Monaco could not load. You can still write and run code here.'
            );
        }
    };

    require(['vs/editor/editor.main'], function () {
        try {
            const language = currentLanguage();
            editor = monaco.editor.create(host, {
                value: codeForLanguage(language),
                language,
                theme: 'vs-dark',
                automaticLayout: true,
                minimap: { enabled: false },
                fontSize: 15,
                scrollBeyondLastLine: false
            });
        } catch (error) {
            createFallbackEditor(
                'Monaco could not start. You can still write and run code here.'
            );
        }
    });
}

async function checkRunStatus() {
    const resultBox = resultEl();
    const workspace = document.querySelector(".coding-workspace");
    const runButton = document.getElementById("run-code-button");

    if (!resultBox || !workspace) return;

    if (!editor) {
        resultBox.textContent = "The code editor is still loading. Please try again.";
        return;
    }

    if (!editor.getValue().trim()) {
        resultBox.textContent = "Please write your solution first.";
        return;
    }

    if (runButton) runButton.disabled = true;
    resultBox.textContent = "Running your code...";

    try {
        const response = await fetch(workspace.dataset.runUrl, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                source_code: editor.getValue(),
                language: languageSelect().value,
                stdin: document.getElementById("program-input").value
            })
        });

        const result = await response.json().catch(() => ({}));

        if (!response.ok || result.error) {
            resultBox.textContent =
                result.error || `Code execution failed (HTTP ${response.status}).`;
            return;
        }

        resultBox.textContent = [
            "Status: " + (result.status || "Unknown"),
            result.stdout ? "Output:\n" + result.stdout : "",
            result.stderr ? "Error:\n" + result.stderr : "",
            result.compile_output
                ? "Compilation:\n" + result.compile_output : "",
            result.message || result.error || "",
            result.time ? "Execution time: " + result.time + " seconds" : ""
        ].filter(Boolean).join("\n\n");

    } catch (error) {
        console.error("Code execution failed:", error);
        resultBox.textContent = error.message ||
            "Unable to reach the code execution service. Please try again.";
    } finally {
        if (runButton) runButton.disabled = false;
    }
}


async function checkSubmitStatus() {
    const resultBox = document.getElementById("execution-result");
    const workspace = document.querySelector(".coding-workspace");
    const submitButton = document.getElementById("submit-code-button");

    if (!resultBox || !workspace) return;

    if (!editor) {
        resultBox.textContent = "The code editor is still loading. Please try again.";
        return;
    }

    if (!editor.getValue().trim()) {
        resultBox.textContent = "Please write your solution first.";
        return;
    }

    if (submitButton) submitButton.disabled = true;
    resultBox.textContent = "Submitting code and checking test cases...";

    try {
        const response = await fetch(workspace.dataset.submitUrl, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                problem_id: workspace.dataset.problemId,
                language: languageSelect().value,
                source_code: editor.getValue()
            })
        });

        const result = await response.json().catch(() => ({}));

        if (!response.ok || result.error) {
            resultBox.textContent =
                result.error || `Submission failed (HTTP ${response.status}).`;
            return;
        }

        resultBox.textContent =
            "Status: " + result.status + "\n" +
            "Test cases passed: " + result.passed + "/" +
            result.total + "\n" +
            "Score: " + result.score +
            (result.details ? "\n\n" + result.details : "") +
            "\n\nYour submission is saved. Open the dashboard to see your updated progress and recent submissions.";

    } catch (error) {
        console.error("Code submission failed:", error);
        resultBox.textContent =
            "Unable to reach the submission endpoint. Check that Flask is running, then try again.";
    } finally {
        if (submitButton) submitButton.disabled = false;
    }
}


document.addEventListener('DOMContentLoaded', function () {
    initializeThemeToggle();
    initializeEditor();
});
