<body>

<h1>Bid-Rigging Radar</h1>

<p>
<i>Which companies bid together suspiciously often, and is it more than chance?</i>
</p>

<p>
Bid-Rigging Radar is a large-scale data analytics system built to surface statistical
red flags of collusion in public procurement. It runs on Ukraine's open Prozorro
e-procurement dataset, one of the most transparent public contracting platforms in the
world, and asks a simple question with a not-so-simple answer: which companies keep
bidding together far more often than chance would allow, and is that pattern worth a
second look?
</p>

<p>
Government procurement typically accounts for 10–15% of national GDP, and bid rigging
quietly inflates the price taxpayers pay for it. Manual audits can't keep pace with tens
of thousands of tenders a year. This project applies a layered set of Big Data and
statistical techniques to do what manual review cannot: scan the entire dataset for
coordinated behavior, while being careful never to call a red flag a conviction.
</p>

<h2>Table of Contents</h2>
<ol>
<li>Why This Exists</li>
<li>Background: The Prozorro Dataset</li>
<li>Problem Statement</li>
<li>How It Works</li>
<li>The Core Statistical Idea</li>
<li>Detecting Closed Bidding Rings</li>
<li>System Architecture</li>
<li>Repository Structure</li>
<li>Tech Stack</li>
<li>Getting Started</li>
<li>Usage Walkthrough</li>
<li>Key Techniques Used</li>
<li>Validation Approach</li>
<li>Ethical Framing</li>
<li>Current Scope and Limitations</li>
<li>Roadmap</li>
<li>FAQ</li>
<li>References</li>
<li>License</li>
</ol>

<h2>Why This Exists</h2>

<p>
No existing open-source tool combines co-bidding frequency analysis, near-duplicate
tender detection, and bidding-ring graph analysis into a single ranked alert system
operating at national scale. Bid-Rigging Radar is an attempt to close that gap, built as
a Big Data Systems project and designed to be defensible, reproducible, and honest about
its own limitations.
</p>

<h2>Background: The Prozorro Dataset</h2>

<p>
Ukraine's Prozorro platform launched in 2015 and is one of the world's most transparent
public procurement systems. Every tender — including competing bidders, bid amounts, and
award outcomes — is published in real time under the Open Contracting Data Standard
(OCDS). That gives this project something rare: a full, public record of who bids
against whom, across years and across sectors, with no need to scrape or infer missing
data.
</p>

<h2>Problem Statement</h2>

<p>
Bid rigging is well documented but extremely difficult to detect without computational
tools. The symptoms this project looks for include:
</p>

<ul>
<li>Company pairs that co-appear across many tenders far more than chance would predict</li>
<li>Rotating win patterns, where the same companies cycle through "winning" turns</li>
<li>Near-identical tender specifications issued by one buyer in rapid succession, suggesting sham competition</li>
<li>Unusually small price drops from the reserve price to the final bid, suggesting losers weren't competing seriously</li>
<li>Closed bidding rings where no outsider ever wins — a spider-trap pattern in the bid graph</li>
</ul>

<h2>How It Works</h2>

<p>
The pipeline ingests raw tender data, treats each tender as a "basket" of bidders, and
layers statistical and graph-based methods on top of each other until only the
genuinely improbable patterns remain.
</p>


```mermaid
flowchart TD
    A[Prozorro OCDS API] --> B[Ingestion and Schema Validation]
    B --> C[HDFS Storage]
    C --> D[A-Priori / PCY Frequent Itemset Mining]
    D --> E[Bonferroni-Corrected Significance Filter]
    C --> F[MinHash + LSH Near-Duplicate Tender Detection]
    C --> G[Bidding Graph Construction]
    G --> H[PageRank Ring Detection]
    C --> I[Supplier Feature Engineering]
    I --> J[k-means / CURE Clustering]
    E --> K[Validation: Shuffled Baseline and Temporal Stability]
    F --> K
    H --> K
    J --> K
    K --> L[Ranked Red-Flag Report]
    L --> M[Interactive Dashboard]
```

<h2>The Core Statistical Idea</h2>

<p>
The Bonferroni correction is the heart of the method. With n companies and T tenders,
the expected number of pairs appearing k or more times by chance is
C(n,2) × P(X ≥ k | Binomial(T, p²)), where p is a company's marginal bid rate. With
n = 10,000 companies and T = 50,000 tenders in a single sector, there are roughly
50 million possible pairs — and even a loose 5% significance level would produce about
2.5 million spurious alerts on its own. The Bonferroni correction raises the per-pair
threshold to 0.05 divided by 50 million, filtering the list down to pairs that are
genuinely extraordinary rather than statistical noise.
</p>

<h2>Detecting Closed Bidding Rings</h2>

<p>
A directed graph is built where every losing bidder in a tender points to that tender's
winner. In an open, competitive market, wins spread across many companies and PageRank
distributes broadly. In a closed ring, the same handful of companies rotate wins among
themselves, and PageRank mass piles up inside the ring, exposing it as what is
effectively a spider trap in the graph — an outsider can bid on every tender in the ring
and never win, which is itself a signal.
</p>


```mermaid
graph LR
    D((Outsider D)) --> A((Company A))
    D --> B((Company B))
    D --> C((Company C))
    A --> B
    B --> C
    C --> A
```

<h2>System Architecture</h2>


```mermaid
flowchart LR
    subgraph Ingest
        A1[Prozorro API]
        A2[Raw JSON Store]
    end
    subgraph Spark Cluster
        B1[Frequency Mining]
        B2[Bonferroni Filtering]
        B3[Graph Analysis]
        B4[Clustering]
    end
    subgraph Output
        C1[Validation Layer]
        C2[Red-Flag Report]
        C3[Dashboard]
    end
    A1 --> A2 --> B1
    A2 --> B3
    A2 --> B4
    B1 --> B2 --> C1
    B3 --> C1
    B4 --> C1
    C1 --> C2 --> C3
```

<h2>Repository Structure</h2>

<pre>
bid-rigging-radar/
  data/
    raw/              Raw OCDS JSON pulled from the Prozorro API, partitioned by year/sector
    processed/        Cleaned tender tables used downstream
  src/
    ingest/           API pagination, schema validation, incremental loading
    mining/           A-Priori, PCY, SON, and the Bonferroni filter module
    graph/            Bidding graph construction and PageRank
    duplicates/       Shingling, MinHash, and LSH for near-duplicate tenders
    cluster/          Feature engineering, k-means, CURE
    validate/         Shuffled-baseline and temporal-split validation
    dashboard/        Interactive dashboard app
  tests/              Unit tests, especially for the Bonferroni and validation modules
  docker/             Docker Compose setup for the pseudo-distributed local cluster
  README.html
</pre>

<h2>Tech Stack</h2>

<ul>
<li>Python 3.10+</li>
<li>PySpark, running on a Docker-based pseudo-distributed local cluster (HDFS and MapReduce semantics)</li>
<li>GraphFrames or NetworkX for PageRank</li>
<li>datasketch (or a hand-rolled implementation) for MinHash/LSH</li>
<li>scikit-learn for k-means, with CURE implemented separately</li>
<li>Pandas for intermediate wrangling</li>
<li>Streamlit or Dash for the interactive dashboard</li>
</ul>

<h2>Getting Started</h2>

<p>
A rough setup sequence for running the project locally:
</p>

<ol>
<li>Clone the repository and set up a Python virtual environment</li>
<li>Install dependencies from the project's requirements file</li>
<li>Bring up the local Docker-based Spark/HDFS cluster</li>
<li>Run the ingestion script against the Prozorro API for a single sector and a two-to-three year window</li>
<li>Run the mining, filtering, graph, and clustering stages in sequence</li>
<li>Launch the dashboard to explore the ranked red-flag report</li>
</ol>

<p>
Exact commands depend on how the Docker Compose and dependency files are structured once
implemented; this section is meant as a map of the sequence rather than a fixed script.
</p>

<h2>Usage Walkthrough</h2>

<p>
A typical run starts narrow and widens only once the pipeline is verified end to end.
First, pull a stratified sample from the Prozorro API and confirm that losing-bidder
fields are actually present for the chosen sector. Then run the A-Priori/PCY stage to
get raw co-bidding counts, apply the Bonferroni filter to cut that list down to
genuinely improbable pairs, and separately run the graph and clustering stages. Finally,
pass everything through the validation harness before trusting any of it, and only then
open the dashboard to browse results.
</p>

<h2>Key Techniques Used</h2>

<ul>
<li>A-Priori, PCY, and SON for distributed frequent itemset mining</li>
<li>Bonferroni-corrected hypothesis testing to filter coincidence from signal</li>
<li>MinHash and LSH with character-level shingling for near-duplicate tender detection in Ukrainian text</li>
<li>PageRank over a winner/loser bidding graph to expose closed rings</li>
<li>k-means and CURE clustering to profile supplier behavior</li>
<li>HDFS and MapReduce/Spark for distributed, fault-tolerant processing at scale</li>
</ul>

<h2>Validation Approach</h2>

<p>
There is no confirmed list of colluding companies to train or test against, so the
project validates itself differently:
</p>

<ul>
<li><b>Shuffled-bidder null baseline:</b> bidder assignments are randomly reshuffled across tenders and the pipeline is re-run; flags that still show up at the same rate under shuffling are not trustworthy signal</li>
<li><b>Temporal stability:</b> the pipeline is fit on one period (for example 2020–2021) and tested on a later period (2022); flagged pairs that don't hold up across time are treated with suspicion</li>
<li><b>Price-drop comparison:</b> flagged groups are compared against unflagged groups on how much prices dropped from the reserve price, as a secondary sanity check</li>
</ul>

<h2>Ethical Framing</h2>

<p>
Every output from this system is a statistical red flag, never proof of wrongdoing.
Company identifiers in the dashboard are anonymized or hashed by default, with
de-identification reserved for authorized researchers only. The framing throughout the
project, in both the code and the dashboard copy, is deliberately conservative.
</p>

<h2>Current Scope and Limitations</h2>

<ul>
<li>Analysis is limited to one sector and a two-to-three year window for the working prototype</li>
<li>The system runs on a local, Docker-based pseudo-distributed cluster rather than production infrastructure</li>
<li>There are no ground-truth labels, so all validation is indirect (shuffled baseline and temporal stability, not a labeled test set)</li>
<li>Tender text is in Ukrainian (Cyrillic script), which is why character-level shingling was chosen over tokenization-based approaches</li>
<li>The co-bidding matrix is extremely sparse, which helps the Bonferroni threshold but requires efficient sparse-matrix joins in the distributed environment</li>
<li>Scaling to the full national dataset would require a cloud Hadoop cluster, such as AWS EMR or Google Dataproc</li>
</ul>

<h2>Roadmap</h2>

<ul>
<li>Expand ingestion to additional sectors beyond the initial prototype scope</li>
<li>Add a content-based and collaborative recommender to surface under-competed tenders for new suppliers</li>
<li>Add a streaming replay mode with Bloom filters for watchlisted supplier IDs</li>
<li>Move from a local Docker cluster to a cloud-hosted Spark cluster for full-scale runs</li>
</ul>

<h2>FAQ</h2>

<p>
<b>Does a flag mean a company is guilty of collusion?</b><br>
No. Every flag is a statistical anomaly worth a closer look, not a legal finding. The
project is explicit about this at every output stage.
</p>

<p>
<b>Why Prozorro specifically?</b><br>
It's one of the few procurement datasets in the world that is both large-scale and
genuinely open, including losing bids and buyer metadata, which most procurement
systems don't publish.
</p>

<p>
<b>Why not just train a machine learning classifier?</b><br>
There's no ground-truth label set of confirmed colluding companies to train or test
against, so a supervised model would have nothing reliable to learn from. The pipeline
relies on statistical significance testing and graph structure instead, validated
indirectly.
</p>

<h2>References</h2>

<ol>
<li>Imhof, Karagök &amp; Rutz (2018). Screening for bid rigging — does it work? <i>Journal of Competition Law &amp; Economics</i>, 14(2), 235–261.</li>
<li>Reeves-Latour &amp; Morselli (2017). Bid-rigging networks and state-corporate illegality in the construction industry. <i>Global Crime</i>, 18(2), 103–131.</li>
<li>Leskovec, Rajaraman &amp; Ullman (2020). <i>Mining of Massive Datasets</i> (3rd ed.). Cambridge University Press.</li>
<li>Open Contracting Partnership (2024). Prozorro OCDS data publication.</li>
<li>Fazekas &amp; Kocsis (2020). Uncovering high-level corruption. <i>British Journal of Political Science</i>, 50(1), 155–164.</li>
<li>Tran, Bui &amp; Vo (2022). Near-duplicate document detection using MinHash-LSH on large text corpora. <i>Applied Sciences</i>, 12(4), 1848.</li>
<li>Dean &amp; Ghemawat (2008). MapReduce: Simplified data processing on large clusters. <i>Communications of the ACM</i>, 51(1), 107–113.</li>
<li>Agrawal &amp; Srikant (1994). Fast algorithms for mining association rules. <i>Proceedings of the 20th VLDB Conference</i>, 487–499.</li>
<li>Park, Chen &amp; Yu (1995). An effective hash-based algorithm for mining association rules. <i>Proceedings of SIGMOD '95</i>, 175–186.</li>
<li>European Commission (2019). Identifying and Reducing Corruption in Public Procurement in the EU.</li>
<li>Transparency International Ukraine (2023). Prozorro: Five years of open procurement.</li>
<li>Ghemawat, Gobioff &amp; Leung (2003). The Google file system. <i>Proceedings of SOSP '03</i>, 29–43.</li>
</ol>

<h2>License</h2>

<p>
Add a license of your choice here (for example MIT or Apache 2.0) before making the
repository public.
</p>

</body>
</html>
