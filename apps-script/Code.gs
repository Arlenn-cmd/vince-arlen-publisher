/**
 * VINCE ARLEN MARKETING API
 *
 * Google Apps Script source for the Vince Arlen Publisher repository.
 * Deploy this script as the web app connected to the marketing spreadsheet.
 *
 * Actions:
 * - getBooksToCache
 * - updateBookCover
 * - getReadyPosts
 * - updatePost
 * - appendPost (also the default when action is omitted for legacy callers)
 *
 * Authentication: Script Properties key API_KEY.
 */

function doGet() {
  return ContentService.createTextOutput("Vince Arlen API is running.");
}

function doPost(e) {
  try {
    if (!e || !e.postData || !e.postData.contents) {
      throw new Error("Missing request data.");
    }

    const data = JSON.parse(e.postData.contents);
    const savedKey = PropertiesService.getScriptProperties().getProperty("API_KEY");

    if (!savedKey || data.apiKey !== savedKey) {
      throw new Error("Unauthorized request.");
    }

    const ss = SpreadsheetApp.getActiveSpreadsheet();
    const sheet = ss.getSheets()[0];

    if (!sheet) throw new Error("Marketing sheet not found.");

    // Return active book records for the cover-cache workflow.
    if (data.action === "getBooksToCache") {
      const booksSheet = ss.getSheetByName("Books");
      if (!booksSheet) throw new Error("Books tab not found.");

      const values = booksSheet.getDataRange().getDisplayValues();
      if (values.length < 2) {
        return jsonResponse({ success: true, books: [], count: 0 });
      }

      const headers = values[0].map(h => String(h).trim());
      const idCol = headers.indexOf("book_id");
      const titleCol = headers.indexOf("title");
      const coverCol = headers.indexOf("cover_link");
      const activeCol = headers.indexOf("active");
      const cachedCol = headers.indexOf("cached_cover_url");

      if ([idCol, titleCol, coverCol, activeCol, cachedCol].includes(-1)) {
        throw new Error(
          "Books tab requires book_id, title, cover_link, active and cached_cover_url."
        );
      }

      const books = [];
      for (let i = 1; i < values.length; i++) {
        const row = values[i];
        if (isActive(row[activeCol])) {
          books.push({
            rowNumber: i + 1,
            book_id: String(row[idCol]).trim(),
            title: String(row[titleCol]).trim(),
            cover_link: String(row[coverCol]).trim(),
            cached_cover_url: String(row[cachedCol]).trim()
          });
        }
      }

      return jsonResponse({ success: true, books, count: books.length });
    }

    // Save the R2 URL for a specific Books row.
    if (data.action === "updateBookCover") {
      const booksSheet = ss.getSheetByName("Books");
      if (!booksSheet) throw new Error("Books tab not found.");

      const rowNumber = Number(data.rowNumber);
      if (
        !Number.isInteger(rowNumber) ||
        rowNumber < 2 ||
        rowNumber > booksSheet.getLastRow()
      ) {
        throw new Error("Invalid Books row number.");
      }

      const headers = getHeaders(booksSheet);
      const idCol = headers.indexOf("book_id") + 1;
      const cachedCol = headers.indexOf("cached_cover_url") + 1;
      if (!idCol || !cachedCol) {
        throw new Error("Books tab is missing book_id or cached_cover_url.");
      }

      const existingId = String(
        booksSheet.getRange(rowNumber, idCol).getDisplayValue()
      ).trim();

      if (existingId !== String(data.bookId || "").trim()) {
        throw new Error("Book ID does not match the requested row.");
      }

      const url = String(data.cachedCoverUrl || "").trim();
      if (!/^https:\/\/\S+$/i.test(url)) {
        throw new Error("Invalid cached cover URL.");
      }

      booksSheet.getRange(rowNumber, cachedCol).setValue(url);
      return jsonResponse({
        success: true,
        message: "Cached cover URL saved.",
        rowNumber,
        bookId: existingId,
        cachedCoverUrl: url
      });
    }

    // Return all columns by header name, including the trend fields in Q:AC.
    if (data.action === "getReadyPosts") {
      const values = sheet.getDataRange().getDisplayValues();
      if (values.length < 2) {
        return jsonResponse({ success: true, posts: [], count: 0 });
      }

      const headers = values[0].map(h => String(h).trim());
      const statusIndex = headers.indexOf("Status");
      const titleIndex = headers.indexOf("Book Title");
      if (statusIndex === -1 || titleIndex === -1) {
        throw new Error("Marketing sheet requires Status and Book Title.");
      }

      const booksSheet = ss.getSheetByName("Books");
      if (!booksSheet) throw new Error("Books tab not found.");

      const bookValues = booksSheet.getDataRange().getDisplayValues();
      if (!bookValues.length) throw new Error("Books tab is empty.");

      const bookHeaders = bookValues[0].map(h => String(h).trim());
      const bookTitleCol = bookHeaders.indexOf("title");
      const activeCol = bookHeaders.indexOf("active");
      const coverCol = bookHeaders.indexOf("cached_cover_url");
      const buyCol = bookHeaders.indexOf("buy_link");

      if ([bookTitleCol, activeCol, coverCol, buyCol].includes(-1)) {
        throw new Error(
          "Books tab requires title, active, cached_cover_url and buy_link."
        );
      }

      const bookLookup = {};
      for (let i = 1; i < bookValues.length; i++) {
        const row = bookValues[i];
        const title = String(row[bookTitleCol]).trim().toLowerCase();
        if (title && isActive(row[activeCol])) {
          bookLookup[title] = {
            cover: String(row[coverCol]).trim(),
            buy: String(row[buyCol]).trim()
          };
        }
      }

      const posts = [];
      for (let i = 1; i < values.length; i++) {
        const row = values[i];
        if (String(row[statusIndex]).trim().toLowerCase() !== "ready") continue;

        const post = {};
        const headerOccurrences = {};
        headers.forEach((header, index) => {
          if (!header) return;
          headerOccurrences[header] = (headerOccurrences[header] || 0) + 1;

          // Caption and Hashtags occur twice: A:P legacy fields first,
          // then the new editorial fields in AB:AC.
          if (header === "Caption" && headerOccurrences[header] === 2) {
            post["New Caption"] = row[index];
          } else if (header === "Hashtags" && headerOccurrences[header] === 2) {
            post["New Hashtags"] = row[index];
          } else if (!Object.prototype.hasOwnProperty.call(post, header)) {
            post[header] = row[index];
          } else {
            post[header + " (Column " + (index + 1) + ")"] = row[index];
          }
        });

        const title = String(row[titleIndex]).trim().toLowerCase();
        const book = bookLookup[title];
        post.rowNumber = i + 1;
        post["Book Cover URL"] = book ? book.cover : "";
        post["Book Buy Link"] = book ? book.buy : "";
        posts.push(post);
      }

      return jsonResponse({ success: true, posts, count: posts.length });
    }

    // Update only supplied fields. Omitted fields are never blanked.
    if (data.action === "updatePost") {
      const rowNumber = Number(data.rowNumber);
      if (
        !Number.isInteger(rowNumber) ||
        rowNumber < 2 ||
        rowNumber > sheet.getLastRow()
      ) {
        throw new Error("Invalid marketing row number.");
      }

      const headers = getHeaders(sheet);
      const postIdColumn = headers.indexOf("Post ID") + 1;
      const statusColumn = headers.indexOf("Status") + 1;
      if (!postIdColumn || !statusColumn) {
        throw new Error("Post ID or Status column is missing.");
      }

      const existingPostId = String(
        sheet.getRange(rowNumber, postIdColumn).getDisplayValue()
      ).trim();

      if (existingPostId !== String(data.postId || "").trim()) {
        throw new Error("Post ID does not match this row.");
      }

      const fieldMap = {
        date: "Date",
        publishTime: "Publish Time",
        bookTitle: "Book Title",
        topic: "Topic",
        caption: "Caption",
        hashtags: "Hashtags",
        imagePrompt1: "Image Prompt 1",
        imagePrompt2: "Image Prompt 2",
        imagePrompt3: "Image Prompt 3",
        imagePrompt4: "Image Prompt 4",
        image1: "Image 1",
        image2: "Image 2",
        image3: "Image 3",
        image4: "Image 4",
        trendTopic: "Trend Topic",
        sourceUrl: "Source URL",
        sourceDate: "Source Date",
        verificationNotes: "Verification Notes",
        bookMatchRationale: "Book Match Rationale",
        slide1Headline: "Slide 1 Headline",
        slide1Body: "Slide 1 Body",
        slide2Headline: "Slide 2 Headline",
        slide2Body: "Slide 2 Body",
        slide3Headline: "Slide 3 Headline",
        slide3Body: "Slide 3 Body",
      };

      const duplicateFields = {
        newCaption: "Caption",
        newHashtags: "Hashtags"
      };

      const updatedFields = [];
      Object.keys(fieldMap).forEach(key => {
        if (!Object.prototype.hasOwnProperty.call(data, key)) return;
        const column = headers.indexOf(fieldMap[key]) + 1;
        if (!column) throw new Error("Missing column: " + fieldMap[key]);
        sheet.getRange(rowNumber, column).setValue(data[key]);
        updatedFields.push(fieldMap[key]);
      });

      // Update the second occurrence of duplicate Caption/Hashtags headers (AB:AC).
      Object.keys(duplicateFields).forEach(key => {
        if (!Object.prototype.hasOwnProperty.call(data, key)) return;
        const matches = [];
        headers.forEach((header, index) => {
          if (header === duplicateFields[key]) matches.push(index + 1);
        });
        if (matches.length < 2) {
          throw new Error(
            "Expected duplicate " + duplicateFields[key] +
            " headers for the legacy and new fields."
          );
        }
        sheet.getRange(rowNumber, matches[1]).setValue(data[key]);
        updatedFields.push(
          duplicateFields[key] + " (second occurrence / AB:AC)"
        );
      });

      // Also accept exact spreadsheet header names for forward compatibility.
      headers.forEach((header, index) => {
        if (
          header &&
          Object.prototype.hasOwnProperty.call(data, header) &&
          !Object.values(fieldMap).includes(header)
        ) {
          sheet.getRange(rowNumber, index + 1).setValue(data[header]);
          updatedFields.push(header);
        }
      });

      if (Object.prototype.hasOwnProperty.call(data, "status")) {
        sheet.getRange(rowNumber, statusColumn).setValue(data.status);
        updatedFields.push("Status");
      }

      return jsonResponse({
        success: true,
        message: "Post updated.",
        rowNumber,
        updatedFields
      });
    }

    // Append a new post by matching object properties to actual header names.
    // An omitted action remains supported for legacy callers.
    if (!data.action || data.action === "appendPost") {
      const headers = getHeaders(sheet);
      const valuesByHeader = {
        "Post ID": data.postId,
        "Date": data.date,
        "Publish Time": data.publishTime,
        "Book Title": data.bookTitle,
        "Topic": data.topic,
        "Caption": data.caption,
        "Hashtags": data.hashtags,
        "Image Prompt 1": data.imagePrompt1,
        "Image Prompt 2": data.imagePrompt2,
        "Image Prompt 3": data.imagePrompt3,
        "Image Prompt 4": data.imagePrompt4,
        "Image 1": data.image1,
        "Image 2": data.image2,
        "Image 3": data.image3,
        "Image 4": data.image4,
        "Status": data.status || "Pending",
        "Trend Topic": data.trendTopic,
        "Source URL": data.sourceUrl,
        "Source Date": data.sourceDate,
        "Verification Notes": data.verificationNotes,
        "Book Match Rationale": data.bookMatchRationale,
        "Slide 1 Headline": data.slide1Headline,
        "Slide 1 Body": data.slide1Body,
        "Slide 2 Headline": data.slide2Headline,
        "Slide 2 Body": data.slide2Body,
        "Slide 3 Headline": data.slide3Headline,
        "Slide 3 Body": data.slide3Body,
        "AB Caption": data.newCaption,
        "AC Hashtags": data.newHashtags
      };

      const headerOccurrences = {};
      const newRow = headers.map(header => {
        headerOccurrences[header] = (headerOccurrences[header] || 0) + 1;

        // The first Caption/Hashtags columns are legacy F:G.
        // Their second occurrences are the new fields in AB:AC.
        if (header === "Caption" && headerOccurrences[header] === 2) {
          return data.newCaption === undefined ? "" : data.newCaption;
        }
        if (header === "Hashtags" && headerOccurrences[header] === 2) {
          return data.newHashtags === undefined ? "" : data.newHashtags;
        }

        if (Object.prototype.hasOwnProperty.call(valuesByHeader, header)) {
          const value = valuesByHeader[header];
          return value === undefined || value === null ? "" : value;
        }
        if (Object.prototype.hasOwnProperty.call(data, header)) {
          return data[header];
        }
        return "";
      });

      sheet.appendRow(newRow);
      return jsonResponse({
        success: true,
        message: "Post appended.",
        rowNumber: sheet.getLastRow(),
        columnsWritten: newRow.length
      });
    }

    throw new Error("Unknown action: " + data.action);

  } catch (error) {
    return jsonResponse({ success: false, error: error.message });
  }
}

function getHeaders(sheet) {
  if (sheet.getLastColumn() < 1) throw new Error("Sheet has no header row.");
  return sheet.getRange(1, 1, 1, sheet.getLastColumn())
    .getDisplayValues()[0]
    .map(h => String(h).trim());
}

function isActive(value) {
  return ["true", "yes", "1", "active"].includes(
    String(value).trim().toLowerCase()
  );
}

function jsonResponse(data) {
  return ContentService.createTextOutput(JSON.stringify(data))
    .setMimeType(ContentService.MimeType.JSON);
}
