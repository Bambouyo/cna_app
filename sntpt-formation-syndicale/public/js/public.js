/* SNTPT Formation Syndicale — interactions front-end (inscription, progression, quiz) */
( function ( $ ) {
	'use strict';

	$( document ).on( 'click', '.sntpt-btn-inscription', function ( e ) {
		e.preventDefault();
		var $btn = $( this );
		var formationId = $btn.data( 'formation-id' );
		var $message = $btn.siblings( '.sntpt-inscription-message' );

		if ( ! window.confirm( sntptFormation.i18n.confirmation_inscription ) ) {
			return;
		}

		$btn.prop( 'disabled', true );

		$.post( sntptFormation.ajaxUrl, {
			action: 'sntpt_inscription',
			nonce: sntptFormation.nonce,
			formation_id: formationId
		} ).done( function ( response ) {
			if ( response.success ) {
				window.location.reload();
			} else {
				$message.text( response.data.message || sntptFormation.i18n.erreur_generique );
				$btn.prop( 'disabled', false );
			}
		} ).fail( function () {
			$message.text( sntptFormation.i18n.erreur_generique );
			$btn.prop( 'disabled', false );
		} );
	} );

	$( document ).on( 'click', '.sntpt-btn-marquer-termine', function ( e ) {
		e.preventDefault();
		var $btn = $( this );
		var leconId = $btn.data( 'lecon-id' );
		var $message = $btn.siblings( '.sntpt-lecon-message' );

		$btn.prop( 'disabled', true );

		$.post( sntptFormation.ajaxUrl, {
			action: 'sntpt_marquer_termine',
			nonce: sntptFormation.nonce,
			lecon_id: leconId
		} ).done( function ( response ) {
			if ( response.success ) {
				$btn.text( '✓ Leçon terminée' );
				$message.text( response.data.message );
				if ( response.data.complete ) {
					$message.append( ' 🎓 Formation terminée, votre certificat est disponible !' );
				}
			} else {
				$message.text( response.data.message || sntptFormation.i18n.erreur_generique );
				$btn.prop( 'disabled', false );
			}
		} ).fail( function () {
			$message.text( sntptFormation.i18n.erreur_generique );
			$btn.prop( 'disabled', false );
		} );
	} );

	$( document ).on( 'submit', '.sntpt-quiz__formulaire', function ( e ) {
		e.preventDefault();
		var $form = $( this );
		var $quiz = $form.closest( '.sntpt-quiz' );
		var $lecon = $form.closest( '.sntpt-lecon' );
		var quizId = $quiz.data( 'quiz-id' );
		var leconId = $lecon.data( 'lecon-id' );
		var $resultat = $quiz.find( '.sntpt-quiz__resultat' );

		var reponses = {};
		$form.find( 'fieldset' ).each( function ( index ) {
			var val = $( this ).find( 'input:checked' ).val();
			if ( typeof val !== 'undefined' ) {
				reponses[ index ] = val;
			}
		} );

		var $submitBtn = $form.find( 'button[type="submit"]' );
		$submitBtn.prop( 'disabled', true );

		$.post( sntptFormation.ajaxUrl, {
			action: 'sntpt_soumettre_quiz',
			nonce: sntptFormation.nonce,
			quiz_id: quizId,
			lecon_id: leconId,
			reponses: reponses
		} ).done( function ( response ) {
			if ( response.success ) {
				var d = response.data;
				var texte = 'Score : ' + d.score + '% (' + d.correct + '/' + d.total + ' bonnes réponses). ';
				texte += d.reussi ? 'Quiz réussi ✔' : 'Quiz non réussi — le seuil requis est de ' + d.seuil + '%. Vous pouvez réessayer.';
				$resultat.text( texte );
				if ( d.lecon_validee ) {
					$resultat.append( ' 🎉 Leçon validée !' );
				}
				$submitBtn.prop( 'disabled', ! d.reussi );
			} else {
				$resultat.text( response.data.message || sntptFormation.i18n.erreur_generique );
				$submitBtn.prop( 'disabled', false );
			}
		} ).fail( function () {
			$resultat.text( sntptFormation.i18n.erreur_generique );
			$submitBtn.prop( 'disabled', false );
		} );
	} );

} )( jQuery );
