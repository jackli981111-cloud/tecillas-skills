#pragma once

// Render the same ordered, explicitly selected paragraphs as Word and HTML.
// No file, URL, web view, template, clipboard or personal archive is opened here.
#import <Cocoa/Cocoa.h>
#import <CoreText/CoreText.h>

@interface TecillasCVParagraph : NSObject
@property(nonatomic, copy) NSString *style;
@property(nonatomic, strong) NSArray *lines;
@property(nonatomic) CGFloat before, after, leading, inset;
@end

@implementation TecillasCVParagraph
@end

static NSColor *TecillasCVColor(unsigned hex) {
    return [NSColor colorWithSRGBRed:(hex >> 16)/255.0 green:((hex >> 8)&255)/255.0
                                blue:(hex&255)/255.0 alpha:1.0];
}

static NSAttributedString *TecillasCVText(NSString *s, CGFloat size, BOOL bold, unsigned hex) {
    NSFont *font = nil;
    if (size >= 24) {
        // The name is the only display type. Keep body text in a clear sans serif.
        BOOL latin = [s canBeConvertedToEncoding:NSISOLatin1StringEncoding];
        font = [NSFont fontWithName:latin ? @"Georgia-Bold" : @"STSongti-SC-Bold" size:size];
    }
    if (!font) font = [NSFont fontWithName:bold ? @"HelveticaNeue-Bold" : @"HelveticaNeue" size:size];
    if (!font) font = [NSFont systemFontOfSize:size weight:bold ? NSFontWeightBold : NSFontWeightRegular];
    NSDictionary *attrs = @{NSFontAttributeName:font, NSLigatureAttributeName:@0,
                            NSForegroundColorAttributeName:TecillasCVColor(hex)};
    return [[NSAttributedString alloc] initWithString:s attributes:attrs];
}

static NSArray *TecillasCVLines(NSAttributedString *text, CGFloat width) {
    CTTypesetterRef typesetter = CTTypesetterCreateWithAttributedString((__bridge CFAttributedStringRef)text);
    if (!typesetter) return nil;
    NSMutableArray *lines = [NSMutableArray array];
    CFIndex length = (CFIndex)text.length, idx = 0;
    while (idx < length) {
        CFIndex n = CTTypesetterSuggestLineBreak(typesetter,idx,width);
        if (n <= 0) n = CTTypesetterSuggestClusterBreak(typesetter,idx,width);
        if (n <= 0 || n > length-idx) break;
        CTLineRef line = CTTypesetterCreateLine(typesetter,CFRangeMake(idx,n));
        if (!line) break;
        [lines addObject:CFBridgingRelease(line)];
        idx += n;
    }
    CFRelease(typesetter);
    return idx == length ? lines : nil;
}

static TecillasCVParagraph *TecillasCVMake(NSDictionary *row, CGFloat width, BOOL english, BOOL rtl) {
    NSString *kind = row[@"style"], *title = row[@"text"];
    NSString *meta = row[@"meta"] ?: @"", *date = row[@"date"] ?: @"";
    if (![title isKindOfClass:NSString.class] || !title.length ||
        ![meta isKindOfClass:NSString.class] || ![date isKindOfClass:NSString.class]) return nil;
    BOOL heading = [kind isEqual:@"Heading1"], name = [kind isEqual:@"Title"];
    BOOL role = [kind isEqual:@"Role"], entry = [kind isEqual:@"Entry"];
    BOOL bullet = [kind isEqual:@"Bullet"], contact = [kind isEqual:@"Contact"];
    BOOL skill = [kind isEqual:@"Skill"];
    if (!heading && !name && !role && !entry && !bullet && !contact && !skill && ![kind isEqual:@"Body"]) return nil;
    if (heading && english) title = title.uppercaseString;
    CGFloat size = name ? 24 : role ? 13 : heading || entry ? 12 : contact ? 10.5 : 11.25;
    unsigned color = name ? 0x503726 : role || heading ? 0x914226 : contact ? 0x624e43 : 0x322c29;
    NSMutableAttributedString *text = [TecillasCVText(title,size,name||heading||role||entry||skill,color) mutableCopy];
    if (heading && english) [text addAttribute:NSKernAttributeName value:@0.8 range:NSMakeRange(0,text.length)];
    if (meta.length) [text appendAttributedString:TecillasCVText([@"  ·  " stringByAppendingString:meta],
                                                                 entry ? 10.4 : 10.6,NO,entry ? 0x624e43 : 0x322c29)];
    // Keep time ranges in the same text run as the organization. PDF readers
    // often collect separately right-aligned dates into an unrelated column.
    if (date.length) [text appendAttributedString:TecillasCVText([@"     /     " stringByAppendingString:date],
                                                                 10,NO,0x624e43)];
    if (rtl) {
        NSMutableParagraphStyle *style = [NSMutableParagraphStyle new];
        style.baseWritingDirection = NSWritingDirectionRightToLeft;
        [text addAttribute:NSParagraphStyleAttributeName value:style range:NSMakeRange(0,text.length)];
    }
    TecillasCVParagraph *p = [TecillasCVParagraph new];
    p.style = kind;
    p.inset = bullet ? 13 : 0;
    p.before = heading ? 15 : entry ? 7 : name ? 0 : role || contact ? 3 : 2;
    p.after = heading ? 6 : 0;
    p.leading = name ? 29 : role ? 18 : heading || entry ? 18 : contact ? 15 : 17.5;
    p.lines = TecillasCVLines(text,width-p.inset-(name ? 52 : 0));
    if (!p.lines.count) return nil;
    return p;
}

// Keep section headers with their first entry and an entry with its first
// bullet. Short paragraphs move intact. Longer ones flow at complete line breaks.
static CGFloat TecillasCVKeep(NSArray<TecillasCVParagraph *> *parts, NSUInteger index) {
    CGFloat height = 0;
    for (NSUInteger i=index; i < parts.count; ++i) {
        TecillasCVParagraph *p = parts[i];
        NSUInteger n = p.lines.count;
        height += p.before + (n <= 6 ? n : 2) * p.leading + p.after;
        if (n > 6 || i+1 >= parts.count) break;
        if ([p.style isEqual:@"Title"] || [p.style isEqual:@"Role"] || [p.style isEqual:@"Heading1"]) continue;
        if ([p.style isEqual:@"Entry"] && [parts[i+1].style isEqual:@"Bullet"]) continue;
        break;
    }
    return height;
}

static void TecillasCVPage(CGContextRef ctx, CGRect page) {
    CGPDFContextBeginPage(ctx,NULL);
    CGContextSetFillColorWithColor(ctx,TecillasCVColor(0xfff9ed).CGColor);
    CGContextFillRect(ctx,page);
}

// A pictorial postmark. Never infer a city, date or initials from private data.
// The title reserves the stamp's entire footprint, even when it wraps.
static void TecillasCVStamp(CGContextRef ctx, CGFloat x, CGFloat y) {
    CGContextSaveGState(ctx);
    CGContextTranslateCTM(ctx,x,y);
    NSColor *ink = TecillasCVColor(0xae5635);
    CGContextSetStrokeColorWithColor(ctx,ink.CGColor);
    CGContextSetFillColorWithColor(ctx,ink.CGColor);
    CGContextSetLineWidth(ctx,0.7);
    CGContextStrokeEllipseInRect(ctx,CGRectMake(-18,-18,36,36));
    CGContextStrokeEllipseInRect(ctx,CGRectMake(-16,-16,32,32));
    CGPoint plane[] = {{-11,1},{11,9},{4,-10},{-1,-4},{7,5},{-4,-2}};
    CGContextAddLines(ctx,plane,6);
    CGContextClosePath(ctx);
    CGContextFillPath(ctx);
    CGContextRestoreGState(ctx);
}

static void TecillasCVPaint(CGContextRef ctx, NSArray<TecillasCVParagraph *> *parts, CGRect page, BOOL rtl) {
    CGFloat left = 49, top = page.size.height-42, bottom = 42, right = page.size.width-left;
    CGFloat y = top;
    id dot = TecillasCVLines(TecillasCVText(@"•",11,YES,0x914226),15).firstObject;
    TecillasCVPage(ctx,page);
    for (NSUInteger i=0; i < parts.count; ++i) {
        TecillasCVParagraph *p = parts[i];
        CGFloat keep = TecillasCVKeep(parts,i);
        if (y < top && y - keep < bottom) {
            CGPDFContextEndPage(ctx);
            TecillasCVPage(ctx,page);
            y = top;
        }
        if (y < top) y -= p.before;
        if ([p.style isEqual:@"Title"]) TecillasCVStamp(ctx,rtl ? left+18 : right-18,y-11);
        for (NSUInteger n=0; n < p.lines.count; ++n) {
            NSUInteger remaining = p.lines.count-n;
            if (y - p.leading * (remaining == 2 ? 2 : 1) < bottom) {
                CGPDFContextEndPage(ctx);
                TecillasCVPage(ctx,page);
                y = top;
            }
            CTLineRef line = (__bridge CTLineRef)p.lines[n];
            CGFloat a = 0, d = 0;
            CTLineGetTypographicBounds(line,&a,&d,NULL);
            CGFloat baseline = y - (p.leading+a-d)/2;
            CGContextSetTextMatrix(ctx,CGAffineTransformIdentity);
            if (n == 0 && p.inset > 0 && dot) {
                CGContextSetTextPosition(ctx,rtl ? right-7 : left+2,baseline);
                CTLineDraw((__bridge CTLineRef)dot,ctx);
            }
            CGFloat lineWidth = CTLineGetTypographicBounds(line,NULL,NULL,NULL);
            CGContextSetTextPosition(ctx,rtl ? right-p.inset-lineWidth : left+p.inset,baseline);
            CTLineDraw(line,ctx);
            y -= p.leading;
        }
        if ([p.style isEqual:@"Heading1"]) {
            CTLineRef line = (__bridge CTLineRef)p.lines.lastObject;
            CGFloat taken = CTLineGetTypographicBounds(line,NULL,NULL,NULL) + 10;
            CGFloat start = rtl ? left : left + taken, end = rtl ? right - taken : right;
            // A single wide path through the heading can split PDF reading order.
            CGContextSetFillColorWithColor(ctx,TecillasCVColor(0xbf8254).CGColor);
            for (CGFloat x=start; x+2.8<end; x+=5.5)
                CGContextFillRect(ctx,CGRectMake(x,y+p.leading/2,2.8,0.6));
        }
        y -= p.after;
    }
    CGPDFContextEndPage(ctx);
}

// Quartz normally appends a small, plain Info dictionary containing the OS
// build and creation time. Clear only its known layout, leaving byte offsets
// unchanged. Future PDF encodings that differ are left untouched.
static void TecillasCVStripInfo(NSMutableData *pdf) {
    NSData *xref = [@"\nxref\n" dataUsingEncoding:NSASCIIStringEncoding];
    NSRange pos = [pdf rangeOfData:xref options:NSDataSearchBackwards range:NSMakeRange(0,pdf.length)];
    if (pos.location == NSNotFound) return;
    NSUInteger n = MIN(pos.location,1024), offset = pos.location - n;
    NSString *tail = [[NSString alloc] initWithBytes:((const char *)pdf.bytes)+offset
                                              length:n encoding:NSISOLatin1StringEncoding];
    NSString *pattern = @"(?s)<< /Producer \\([^<>]*?Quartz PDFContext\\)\\s+/CreationDate\\s*"
                        @"\\(D:[^()<>]*\\)\\s+/ModDate\\s*\\(D:[^()<>]*\\) (?=>>\\nendobj$)";
    NSRange info = [tail rangeOfString:pattern options:NSRegularExpressionSearch];
    if (info.location == NSNotFound || info.length <= 3 || NSMaxRange(info) > n) return;
    memset(((char *)pdf.mutableBytes)+offset+info.location+2,' ',info.length-2);
}

static NSData *TecillasResumePDF(NSDictionary *data) {
    if (![data isKindOfClass:NSDictionary.class] || ![data[@"lines"] isKindOfClass:NSArray.class]) return nil;
    NSArray *rows = data[@"lines"];
    if (!rows.count || rows.count > 10000) return nil;
    BOOL english = [data[@"lang"] isEqual:@"en"], rtl = [data[@"lang"] isEqual:@"ar"];
    CGRect page = english ? CGRectMake(0,0,612,792) : CGRectMake(0,0,595.28,841.89);
    NSMutableArray *parts = [NSMutableArray array];
    for (NSDictionary *row in rows) {
        if (![row isKindOfClass:NSDictionary.class]) return nil;
        TecillasCVParagraph *p = TecillasCVMake(row,page.size.width-98,english,rtl);
        if (!p) return nil;
        [parts addObject:p];
    }
    NSMutableData *result = [NSMutableData data];
    CGDataConsumerRef consumer = CGDataConsumerCreateWithCFData((__bridge CFMutableDataRef)result);
    if (!consumer) return nil;
    CGContextRef ctx = CGPDFContextCreate(consumer,&page,NULL);
    CGDataConsumerRelease(consumer);
    if (!ctx) return nil;
    @try {
        TecillasCVPaint(ctx,parts,page,rtl);
    } @catch (NSException *exc) {
        return nil;
    } @finally {
        CGPDFContextClose(ctx);
        CGContextRelease(ctx);
    }
    TecillasCVStripInfo(result);
    return result.length ? result : nil;
}
