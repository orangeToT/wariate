const form = document.forms[0];
let current_jobs = 0;
let job_wrapper = document.getElementById("job_wrapper");

function createElement(tag, attributes = {}) {
    const element = document.createElement(tag);
    for (attr in attributes) {
        element[attr] = attributes[attr];
    }
    return element;
}

document.getElementById("add_button").addEventListener("click", (ev) => {
    current_jobs++;
    const job_div = createElement("div");

    const job_name = createElement("input", {
        type: "text",
        name: `j${current_jobs}name`,
        required: true,
    });

    const job_required_member_count = createElement("input", {
        type: "number",
        name: `j${current_jobs}required_member_count`,
        required: true,
        value: 1,
    });

    const job_start_datetime = createElement("input", {
        type: "datetime-local",
        name: `j${current_jobs}start_datetime`,
        required: true,
    });

    const job_end_datetime = createElement("input", {
        type: "datetime-local",
        name: `j${current_jobs}end_datetime`,
    });

    const job_sub_job = createElement("select", {
        multiple: true,
        name: `j${current_jobs}sub_job`,
        id: `j${current_jobs}`,
    });
    job_sub_job.addEventListener("change", (ev) => {
        for (const option of ev.target.options) {
            if (option.selected) {
                Array.from(form[`${option.value}sub_job`].options).find(
                    (o) => o.value === job_sub_job.id
                ).selected = true;
            } else {
                Array.from(form[`${option.value}sub_job`].options).find(
                    (o) => o.value === job_sub_job.id
                ).selected = false;
            }
        }
    });
    for (let i = 1; i < current_jobs; i++) {
        let option = createElement("option", {
            value: `j${i}`,
            textContent: `Job${i}`,
        });
        job_sub_job.appendChild(option);
    }

    for (const job_added of job_wrapper.children) {
        let option = createElement("option", {
            value: `j${current_jobs}`,
            textContent: `Job${current_jobs}`,
        });
        job_added.lastChild.appendChild(option);
    }

    job_div.appendChild(job_name);
    job_div.appendChild(job_required_member_count);
    job_div.appendChild(job_start_datetime);
    job_div.appendChild(job_end_datetime);
    job_div.appendChild(job_sub_job);
    job_wrapper.appendChild(job_div);
});

form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const job_table = {
        name: form.table_name.value,
        start_date: form.table_start_date.value,
        end_date: form.table_end_date.value,
    };
    const jobs = [];
    for (let job_id = 1; job_id < current_jobs + 1; job_id++) {
        jobs.push({
            name: form[`j${job_id}name`].value,
            required_member_count: form[`j${job_id}required_member_count`].value,
            start_datetime: form[`j${job_id}start_datetime`].value,
            end_datetime: form[`j${job_id}end_datetime`].value,
            sub_job: Array.from(form[`j${job_id}sub_job`].options)
                .filter((o) => o.selected)
                .map((o) => o.value),
        });
    }
    const formData = {
        job_table: job_table,
        jobs: jobs,
    };
    try {
        const response = await fetch("", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": form.csrfmiddlewaretoken.value,
            },
            body: JSON.stringify(formData),
        });

        if (!response.ok) {
            console.error("サーバーエラー:", response.status);
            alert("送信に失敗しました。");
        }
    } catch (error) {
        console.error("通信エラー:", error);
        alert("ネットワークエラーが発生しました。");
    }
});
