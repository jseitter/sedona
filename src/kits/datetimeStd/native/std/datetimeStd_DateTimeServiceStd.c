//
// Copyright (c) 2009 Tridium, Inc.
// Licensed under the Academic Free License version 3.0
//
// History:
//   24 Feb 09  Dan Giorgis  Creation
//

#include "sedona.h"

#include "datetimeStd_DateTimeServiceStd.h"
#include <time.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>

#ifdef _WIN32
#if !defined(__MINGW32__)
extern long _timezone;
extern int _daylight;
#endif
#define DAYLIGHT _daylight
#define TIMEZONE _timezone
#else
extern long timezone;
extern int daylight;
#define DAYLIGHT daylight
#define TIMEZONE timezone
#endif

////////////////////////////////////////////////////////////////
// Native Methods
////////////////////////////////////////////////////////////////

// long doNow()
int64_t datetimeStd_DateTimeServiceStd_doNow(SedonaVM* vm, Cell* params)
{
  time_t now = time(NULL);
  int64_t nanos;
  now -= SEDONA_EPOCH_OFFSET_SECS;
  nanos = ((int64_t) now * 1000 * 1000 *1000);
  return nanos;
}

Cell datetimeStd_DateTimeServiceStd_doGetUtcOffset(SedonaVM* vm, Cell* params)
{
  Cell result;
  time_t now;
  struct tm* lcltime;

  tzset();   // the zone may have changed: read it again
  now     = time(NULL);
  lcltime = localtime(&now);

#if defined(__GLIBC__) || defined(__APPLE__) || defined(__FreeBSD__) || \
    defined(__NetBSD__) || defined(__OpenBSD__) || defined(__EMSCRIPTEN__) || \
    (defined(__linux__) && !defined(__ANDROID__))
  //  the offset of local time from UTC now, daylight saving included
  result.ival = lcltime != NULL ? (int)lcltime->tm_gmtoff : -(int)TIMEZONE;
#else
  //  timezone is the standard time's difference to UTC, west positive, so
  //  it is negated. DAYLIGHT only says that the zone has daylight saving
  //  rules; whether they are in effect now is tm_isdst.
  result.ival = -(int)TIMEZONE;
  if (lcltime != NULL && lcltime->tm_isdst > 0)
      result.ival += 3600;
#endif

  return result;
}  
