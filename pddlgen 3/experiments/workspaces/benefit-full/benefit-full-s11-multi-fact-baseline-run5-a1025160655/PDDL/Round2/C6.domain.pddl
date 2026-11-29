(define (domain crane-blocks-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?x - object)
    (heavy ?x - object)
    (heavy-capable ?x - object)
    (marked ?x - object)
    (on ?x1 ?x2 - object)
    (ontable ?x1 ?x2 - object)
    (sealed ?x1 - object)
    (table-full ?x1 - object)
    (holding ?c - crane ?b - block)
  )

  (:action inspect-and-mark
    :parameters (?b - block)
    :precondition (not (marked ?b))
    :effect (marked ?b)
  )

  (:action pickup-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (marked ?b) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)) (flagged ?b))
  )

  (:action pickup-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (marked ?b) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)) (flagged ?b))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (marked ?b) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under) (holding ?c ?b) (flagged ?b))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (marked ?b) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under) (holding ?c ?b) (flagged ?b))
  )

  (:action put-down-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (flagged ?b))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (holding ?c ?b)) (table-full ?t) (not (flagged ?b)) (not (marked ?b)))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (flagged ?b))
    :effect (and (handempty ?c) (clear ?b) (on ?b ?under) (not (clear ?under)) (not (holding ?c ?b)) (not (flagged ?b)) (not (marked ?b)) (sealed ?b))
  )
)
