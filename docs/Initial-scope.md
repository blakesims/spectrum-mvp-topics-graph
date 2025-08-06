Create a graph theoretic model of all of typical high school mathematics in Australia that captures:

1. Topics/subtopics/possibly subsubtopics etc. as you see fit according to required topic granularity
   DEFN: Topic granularity: The necessary level of granularity in topics/subtopics etc. which map onto student performance and experience.
   Eg. 'fractions' is not granual enough, either is: 'fractions/adding-subtracting' and 'fraction/multiplication-subtraction' since just because a student can sum some fractions doesn't mean they can add others, eg. they might be able to sum fractions with common denominators, but not with different denoms, same goes for when one fo the denominators is the lowest common multiple versus when they are coprime etc.

2. Topics/subtopic dependancy relations - eg. to master applications of fractions a student needs to know both (some subtopics of) algebra and basic fractions.

Before starting, please start by thinking ahead and clarifying the task by asking follow up questions.

## Clarifying Questions:

1. **Scope of Years/Levels**:

   - Should this cover Years 7-10 (junior secondary), Years 11-12 (senior secondary), or both?
   - For senior years, which mathematics subjects should I include? (Essential/General/Mathematical Methods/Specialist Mathematics)

2. **Curriculum Framework**:

   - Should I base this on the Australian Curriculum (ACARA) or a specific state implementation (e.g., VCE in Victoria, HSC in NSW)?

3. **Dependency Types**:

   - Should I distinguish between different types of dependencies? For example:
     - **Hard prerequisites** (absolutely required)
     - **Soft prerequisites** (helpful but not essential)
     - **Co-requisites** (typically learned together)
     - **Reinforcement relationships** (topics that strengthen each other)

4. **Output Format**:

   - How would you like the graph represented?
     - Adjacency list/matrix?
     - Visual diagram/network?
     - Formal graph notation with vertex and edge sets?
     - Hierarchical structure with clear dependency chains?

5. **Granularity Examples**:

   - Your fractions example is excellent. Should I apply similar granularity to:
     - Algebraic manipulation (factoring different types, expanding different forms)
     - Trigonometry (exact values vs general angles, different quadrants)
     - Calculus concepts (if included)
     - Statistics and probability subdivisions

6. **Skills vs Content**:
   - Should I include meta-mathematical skills like:
     - Problem-solving strategies
     - Mathematical communication/proof writing
     - Calculator/technology skills
     - Or focus purely on content knowledge?

# Answers:

1.  Just junior secondyar for now
2.  Let's focus on Victoria
3.  Yes, include different types of dependencies
4.  Suggested approach, refine if necessary/where appropriate:

- graph details are stored in json
- visualised using a script in html with js if needed or python

5. Yes make sure the granulirty is universal
6. Leave out these, for the first version simple concrete 'units'
