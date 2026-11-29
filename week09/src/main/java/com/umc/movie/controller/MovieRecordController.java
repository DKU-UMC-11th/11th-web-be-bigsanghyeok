package com.umc.movie.controller;

import com.umc.movie.dto.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.responses.ApiResponses;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import io.swagger.v3.oas.annotations.tags.Tag;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.ExampleObject;

import com.umc.movie.dto.CreateMovieRecordRequest;
import com.umc.movie.dto.MovieRecordResponse;
import com.umc.movie.interceptor.AuthInterceptor;
import com.umc.movie.service.MovieRecordService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestAttribute;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "영화 기록")
@RestController
@RequiredArgsConstructor
public class MovieRecordController {

    private final MovieRecordService movieRecordService;

    @Operation(summary = "평점과 선택적 즐겨찾기 저장", description = "JWT Bearer 토큰 필수. 검증된 토큰에서 요청자를 식별합니다. addToFavorites=true이면 평점과 즐겨찾기를 하나의 트랜잭션으로 저장합니다.")
    @SecurityRequirement(name = "bearerAuth")
    @ApiResponses({
            @io.swagger.v3.oas.annotations.responses.ApiResponse(responseCode = "201", description = "평점과 선택적 즐겨찾기 저장 성공"),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(responseCode = "400", description = "400: COMMON4001", content = @Content(mediaType = "application/json", examples = @ExampleObject(value = "{\"isSuccess\": false, \"code\": \"COMMON4001\", \"message\": \"요청을 처리할 수 없습니다.\", \"result\": null}"))),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(responseCode = "401", description = "401: AUTH401_2 / AUTH401_3 / AUTH401_4", content = @Content(mediaType = "application/json", examples = @ExampleObject(value = "{\"isSuccess\": false, \"code\": \"AUTH401_2\", \"message\": \"요청을 처리할 수 없습니다.\", \"result\": null}"))),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(responseCode = "404", description = "404: MEMBER404_1", content = @Content(mediaType = "application/json", examples = @ExampleObject(value = "{\"isSuccess\": false, \"code\": \"MEMBER404_1\", \"message\": \"요청을 처리할 수 없습니다.\", \"result\": null}"))),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(responseCode = "409", description = "409: RATING409_1 / FAVORITE409_1", content = @Content(mediaType = "application/json", examples = @ExampleObject(value = "{\"isSuccess\": false, \"code\": \"RATING409_1\", \"message\": \"요청을 처리할 수 없습니다.\", \"result\": null}")))
    })
    @PostMapping("/movie-records")
    public ResponseEntity<ApiResponse<MovieRecordResponse>> create(
            @Parameter(hidden = true) @RequestAttribute(AuthInterceptor.MEMBER_ID) Long memberId,
            @RequestBody @Valid CreateMovieRecordRequest request
    ) {
        MovieRecordResponse response = movieRecordService.create(memberId, request);
        return ResponseEntity.status(201)
                .body(ApiResponse.created("영화 기록을 저장했습니다.", response));
    }
}
