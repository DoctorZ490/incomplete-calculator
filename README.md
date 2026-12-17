# Incomplete Calculator

**For teachers who use Canvas.** A student is making up work to clear an Incomplete. What will their semester grade be? Type in the new scores, and this shows you.

![The calculator, showing a made-up student's Canvas grade of 81.25% next to a recalculated grade of 77.80%](pictures/grade-page.png)

*This student is made up. The purple rows are scores the teacher typed in.*

- **It can't change anything in Canvas.** You still enter the final grade yourself.
- **It's free,** and you don't need any special computer skills.
- **Student information stays on your computer.**

**You need:** a Windows computer (not a Mac or Chromebook), and a Canvas class that uses weighted assignment groups, such as Homework 20% and Tests 60%.

**Jump to:** [Set it up](#set-it-up) · [Use it](#use-it) · [If something goes wrong](#if-something-goes-wrong) · [Questions](#questions)

---

## Set it up

You do this once. It takes about 5 minutes.

1. **Download it.** Scroll to the top of this page, click the green **Code** button, then click **Download ZIP**. You don't need to sign in or make an account.
2. **Unzip it.** Open your **Downloads** folder. Right-click **incomplete-calculator-main**, choose **Extract All**, then click **Extract**.
3. **Move it somewhere it can stay.** Drag the new folder into **Documents**. The calculator runs from this folder, so don't delete it.
4. **Run the setup.** Open the folder and double-click **Set up** (it may say **Set up.bat**). If you see another folder inside with the same name, open that one first.
   - If a blue box says **Windows protected your PC**, click **More info**, then **Run anyway**. Windows shows this for small programs it doesn't recognize.
5. **Wait.** A window with plain text opens. The first time can take a few minutes, and it may look like nothing is happening.

When it's done, the calculator opens in your web browser.

**Next time,** double-click **Incomplete Calculator** on your desktop. You don't need to run the setup again.

> **Leave the small text window open while you work.** It runs the calculator. When you're finished, close it.

---

## Use it

You need two things from Canvas: your gradebook, and a page that lists your groups and weights. On the calculator's first page, click **Use a CSV**. Keep that page open, and open Canvas in another tab.

### Step 1. Save your gradebook

A CSV is a simple spreadsheet file. Canvas makes it for you.

1. In Canvas, open the class and click **Grades**.
2. Show only the semester you want. Click **Apply Filters**, choose **Grading Periods**, then pick the semester. If your class doesn't have semesters in Canvas, skip this.
3. Click **Export**, then **Export Current Gradebook View**.
   - Don't pick **Export Entire Gradebook**. It ignores the semester you picked.
4. Canvas saves the file in your **Downloads** folder. Its name has the word **Grades** in it.
5. In the calculator, click **Choose File** and pick that file. You don't need to open it first.

### Step 2. Copy your groups and weights

1. Go back to the Canvas **Grades** page. Click the web address at the top of the browser and press **Ctrl+C** to copy it.
2. In the calculator, click the address box and press **Ctrl+V** to paste it.
3. Click **Open the groups page**. A page full of code opens. **That's what it should look like.**
4. Click anywhere on that page. Press **Ctrl+A** to select everything, then **Ctrl+C** to copy it.
5. Go back to the calculator, click the big box, and press **Ctrl+V**.
6. Click **Continue**.

![The page where you choose the gradebook file and paste the groups](pictures/use-a-csv.png)

### Step 3. Pick the student and type the scores

1. Pick the student and click **Show the grade book**.
2. Find the work they made up. Type the new score in the **Override** box. If you leave a box empty, it uses the score from Canvas.
3. Read the new grade at the top, under **Recalculated grade**. It updates as you type and saves by itself.

### Before you use "Fill blanks with 0"

This button counts all the blank work that's past due as 0. **Check those assignments in Canvas first.** The gradebook file can't tell the difference between:

- work the student never turned in, and
- work the student turned in that you haven't graded yet.

If any of it is waiting to be graded, don't use the button. Type a 0 only for the work that's really missing.

---

## If something goes wrong

| What you see | What to do |
|---|---|
| **Windows protected your PC** | Click **More info**, then **Run anyway**. If there's no **Run anyway** button, your school may block new programs. Ask your tech department, or use a home computer if your school allows that. |
| **Unzip the whole folder first** | You opened **Set up** from inside the zip. Do step 2 of the setup, then open the new folder. |
| **Setup didn't finish** | Check your internet and run **Set up** again. It's safe to run more than once. If it keeps failing, your school's internet may block the download. Ask your tech department. |
| **This site can't be reached** | The small text window was closed. Double-click **Incomplete Calculator** on your desktop. |
| **The desktop icon flashes and closes** | The folder was probably moved or deleted. Open the folder and run **Set up** again. If it's gone, download it again. |
| **The groups page asks you to sign in** | Sign in to Canvas in the same browser, then click **Open the groups page** again. |
| **The pasted text isn't complete** | On the groups page, press **Ctrl+A** before **Ctrl+C**, then paste again. |
| **The CSV and the pasted text are from different classes** | Get the file and the groups page from the same class. |
| **That file isn't a Canvas gradebook export** | Pick the file that Canvas's **Export** button saved. If you changed it in Excel, export it again. |
| **This class doesn't weight its assignment groups** | The calculator only works for classes with weighted groups. |
| **These scores work out to one grade, but the CSV says another** | Export the file and copy the groups page again, at the same time. If the message comes back, don't use the new grade until you know why. |

---

## Questions

**Can this change a student's grade in Canvas?**
No. It only reads. Nothing you type is sent to Canvas.

**Where does student information go?**
It stays on your computer. Each calculation is saved with the student's name and scores, so you can open it again from the calculator's first page. To remove one, open it and click **Delete this calculation**. The gradebook file stays in your Downloads folder until you delete it.

**Why can a grade go *down* when a student makes up work?**
Canvas leaves blank work out of the grade. Once it has a score, it counts. A made-up test with a low score can pull the grade below where it started.

**Why is an assignment missing from the list?**
The calculator leaves out assignments that are from another semester, aren't published, weren't given to this student, or don't count toward the final grade. If an assignment has **no due date**, Canvas may put it in the last semester of the year.

**There's nothing in the Final Exam group yet. What happens?**
Canvas spreads its weight over the other groups, and so does the calculator. To count it as a zero instead, type a 0 for the final.

**Does it handle extra credit?**
Yes. You can type a score higher than the points possible, up to twice the points.

**Does it handle "drop the lowest score"?**
No. If your class uses that rule, the page warns you, because the grade may not match Canvas.

**How do I get a newer version?**
Download it and run **Set up** again. Your saved calculations aren't affected.

**How do I remove it?**
Close the small text window. Delete the **Incomplete Calculator** icon and the folder in Documents. Then press the **Windows key + R**, type `%USERPROFILE%`, and press Enter. Delete `incomplete_calculator_python` and `incomplete_calculator_data`. The second one holds your saved calculations.

---

## Optional: connect to Canvas instead

If you'll use this often, you can connect it to your Canvas account. Then you pick the class, semester, and student from menus, with no file to export. It can also tell missing work from work that's waiting to be graded.

This needs a Canvas **access token**. Many schools don't let teachers make one. If yours doesn't, use the steps above.

1. In Canvas, click **Account**, then **Settings**, and find **New Access Token**. Make one and copy it.
2. On the calculator's first page, click **Connect**. Type your school's Canvas address and paste the token.

**Treat the token like a password.** Anyone who has it can get into your Canvas account. Never email it or share it.

---

<details>
<summary>For whoever maintains this</summary>

- The grade math is in `calculator/weighted_grade.py`.
- `scripts/check_calculator.py` tests the calculator with made-up students.
- `scripts/check_setup.py` tests the setup on a throwaway copy.

</details>

Free to use, change, and share under the [MIT License](LICENSE). It comes with no warranty, so check a grade before you rely on it.
