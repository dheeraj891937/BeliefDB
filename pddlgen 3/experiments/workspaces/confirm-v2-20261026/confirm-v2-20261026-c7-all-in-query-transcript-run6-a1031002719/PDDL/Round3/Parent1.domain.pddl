(define (domain blocks-crane-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?b - block)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (flagged ?t)) (not (heavy ?b)) (not (sealed ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (holding ?c ?b))
  )

  (:action pick-up-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c) (not (sealed ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (holding ?c ?b))
  )

  (:action put-down
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (ontable ?b ?t) (clear ?b) (table-full ?t))
  )

  (:action unstack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (on ?b ?under) (clear ?b) (not (heavy ?b)) (not (sealed ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (on ?b ?under)) (not (clear ?b)) (holding ?c ?b) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (on ?b ?under) (clear ?b) (heavy ?b) (heavy-capable ?c) (not (sealed ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (on ?b ?under)) (not (clear ?b)) (holding ?c ?b) (clear ?under))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (not (holding ?c ?b)) (not (clear ?under)) (handempty ?c) (on ?b ?under) (clear ?b))
  )
)
