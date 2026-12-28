# Episode and credit catalogs

These prototype records answer questions about release dates, episode titles and production credits. They cannot establish a character's motives, a creator's personal experiences, the plot of an episode or the inspiration behind an invention. The catalog counts measure lookup coverage only.

## Data sources and license

[TVmaze](https://www.tvmaze.com/api#licensing) provides the data under [Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/). The adapted data in `personalities/rick/catalog.json` and `personalities/kishimoto/catalog.json` carry that same license. Each record links to its TVmaze episode page. Keep that attribution, the license and notice of changes with any redistributed adaptation. TVmaze does not endorse this project.

The December 28, 2026 snapshot covers [Naruto](https://www.tvmaze.com/shows/495/naruto), [Naruto Shippuden](https://www.tvmaze.com/shows/488/naruto-shippuden), [Boruto](https://www.tvmaze.com/shows/23796/boruto-naruto-next-generations) and [Rick and Morty](https://www.tvmaze.com/shows/216/rick-and-morty).

The importer selects factual fields, calculates overall episode order, groups role credits by episode and adds search aliases and original sentence templates. No scripts, descriptions, artwork or audio are included. Guest credits do not cover the entire regular cast. A missing entry cannot establish that a person did not contribute.

## Rebuilding and interpreting the data

Run `python tools/import_catalog.py` manually with internet access. The importer uses standard-library HTTPS requests with pacing and retries. It takes the regular episode list in TVmaze order, omits future dates, and fetches guest cast and crew for each Rick and Morty episode. Specials are excluded. Later snapshots can differ.

The Japanese series have 220, 500 and 293 regular episodes respectively. The 1,013 entries use each series' own overall numbering. TVmaze groups these series by calendar year, so aliases such as `S2002E01` refer to TVmaze's scheme. Streaming services can use other numbering. Air dates reflect the original release listed by TVmaze, which can differ from a local dub or streaming premiere.

Rick and Morty has 866 entries covering 91 regular episodes. The catalog includes 91 episode records, 591 episode-specific guest voice role records and 184 crew role records. Multiple performers sharing a role in an episode appear together. The snapshot passed checks for unique titles and text within each catalog, expected episode URL counts, TVmaze host, alias format and record type.

Use the series and episode number together when possible. A title or guest name alone can match multiple entries. Character names are production credits and must not be presented as evidence of relationships in the story.
